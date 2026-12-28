"""Tests for JWT authentication, RBAC roles, token blacklist, and store isolation."""

from __future__ import annotations

import pytest
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.stores.models import Store


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def stores(db):
    store_a = Store.objects.create(name="Store Alpha", code="STR-A")
    store_b = Store.objects.create(name="Store Beta", code="STR-B")
    inactive_store = Store.objects.create(name="Store Inactive", code="STR-OFF", is_active=False)
    return {"a": store_a, "b": store_b, "inactive": inactive_store}


@pytest.fixture
def users(db, stores):
    admin = User.objects.create_user(
        username="admin_user",
        password="StrongPassword123!",
        role=User.Role.ADMIN,
    )
    manager_a = User.objects.create_user(
        username="manager_a",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=stores["a"],
    )
    staff_a = User.objects.create_user(
        username="staff_a",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=stores["a"],
    )
    staff_no_store = User.objects.create_user(
        username="staff_orphan",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=None,
    )
    staff_inactive_store = User.objects.create_user(
        username="staff_inactive_store",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=stores["inactive"],
    )
    return {
        "admin": admin,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "staff_no_store": staff_no_store,
        "staff_inactive_store": staff_inactive_store,
    }


def _login(client: APIClient, username: str, password: str = "StrongPassword123!"):
    return client.post(
        reverse("auth-login"),
        {"username": username, "password": password},
        format="json",
    )


@pytest.mark.django_db
def test_unauthenticated_requests_rejected(stores):
    client = APIClient()
    assert client.get(reverse("auth-me")).status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get(reverse("user-list-create")).status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get(reverse("store-list")).status_code == status.HTTP_401_UNAUTHORIZED
    assert (
        client.get(reverse("store-detail", args=[stores["a"].id])).status_code
        == status.HTTP_401_UNAUTHORIZED
    )


@pytest.mark.django_db
def test_login_issues_jwt_with_claims_and_rejects_invalid_or_unassigned(users):
    client = APIClient()

    res = _login(client, "manager_a")
    assert res.status_code == status.HTTP_200_OK
    assert "access" in res.data and "refresh" in res.data
    assert res.data["user"]["role"] == User.Role.MANAGER
    assert res.data["user"]["store"]["code"] == "STR-A"

    token = AccessToken(res.data["access"])
    assert token["role"] == User.Role.MANAGER
    assert token["store_id"] == users["manager_a"].store_id

    bad_pw = _login(client, "manager_a", "WrongPassword!")
    assert bad_pw.status_code == status.HTTP_401_UNAUTHORIZED

    orphan = _login(client, "staff_orphan")
    assert orphan.status_code == status.HTTP_401_UNAUTHORIZED

    inactive_store = _login(client, "staff_inactive_store")
    assert inactive_store.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_refresh_rotation_and_logout_blacklist(users):
    client = APIClient()
    login_res = _login(client, "staff_a")
    access = login_res.data["access"]
    refresh = login_res.data["refresh"]

    # Rotate refresh token
    refresh_res = client.post(reverse("auth-refresh"), {"refresh": refresh}, format="json")
    assert refresh_res.status_code == status.HTTP_200_OK
    new_refresh = refresh_res.data["refresh"]
    assert new_refresh != refresh

    # Old refresh token is blacklisted after rotation
    reused_old = client.post(reverse("auth-refresh"), {"refresh": refresh}, format="json")
    assert reused_old.status_code == status.HTTP_401_UNAUTHORIZED

    # Logout blacklists the active refresh token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    logout_res = client.post(reverse("auth-logout"), {"refresh": new_refresh}, format="json")
    assert logout_res.status_code == status.HTTP_204_NO_CONTENT

    after_logout = client.post(reverse("auth-refresh"), {"refresh": new_refresh}, format="json")
    assert after_logout.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_role_based_access_on_user_management(users, stores):
    client = APIClient()

    # STAFF and MANAGER are forbidden from user management
    for role_key in ("staff_a", "manager_a"):
        client.force_authenticate(user=users[role_key])
        assert client.get(reverse("user-list-create")).status_code == status.HTTP_403_FORBIDDEN
        assert (
            client.post(
                reverse("user-list-create"),
                {
                    "username": "new_staff",
                    "password": "StrongPassword123!",
                    "role": User.Role.STAFF,
                    "store": stores["a"].id,
                },
                format="json",
            ).status_code
            == status.HTTP_403_FORBIDDEN
        )

    # ADMIN can list and create users with valid store assignment
    client.force_authenticate(user=users["admin"])
    assert client.get(reverse("user-list-create")).status_code == status.HTTP_200_OK

    invalid_res = client.post(
        reverse("user-list-create"),
        {
            "username": "missing_store_staff",
            "password": "StrongPassword123!",
            "role": User.Role.STAFF,
        },
        format="json",
    )
    assert invalid_res.status_code == status.HTTP_400_BAD_REQUEST

    create_res = client.post(
        reverse("user-list-create"),
        {
            "username": "created_staff",
            "password": "StrongPassword123!",
            "role": User.Role.STAFF,
            "store": stores["a"].id,
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    created_user = User.objects.get(username="created_staff")
    assert created_user.check_password("StrongPassword123!")
    assert created_user.store_id == stores["a"].id


@pytest.mark.django_db
def test_store_scope_isolation(users, stores):
    client = APIClient()

    # STAFF and MANAGER only see their own store and get 403 on other stores
    for role_key in ("staff_a", "manager_a"):
        client.force_authenticate(user=users[role_key])
        list_res = client.get(reverse("store-list"))
        assert list_res.status_code == status.HTTP_200_OK
        assert [s["code"] for s in list_res.data] == ["STR-A"]

        own_res = client.get(reverse("store-detail", args=[stores["a"].id]))
        assert own_res.status_code == status.HTTP_200_OK

        other_res = client.get(reverse("store-detail", args=[stores["b"].id]))
        assert other_res.status_code == status.HTTP_403_FORBIDDEN

        mismatch_query = client.get(
            f"{reverse('store-detail', args=[stores['a'].id])}?store_id={stores['b'].id}"
        )
        assert mismatch_query.status_code == status.HTTP_403_FORBIDDEN

    # ADMIN sees all stores and can access any store
    client.force_authenticate(user=users["admin"])
    admin_list = client.get(reverse("store-list"))
    assert admin_list.status_code == status.HTTP_200_OK
    assert len(admin_list.data) == 3
    admin_detail = client.get(reverse("store-detail", args=[stores["b"].id]))
    assert admin_detail.status_code == status.HTTP_200_OK
