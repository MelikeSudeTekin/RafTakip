"""Tests for Phase 09 operational staff tasks (assignment, transitions, scoping)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.catalog.models import Category, Product
from apps.inventory.models import LotBatch
from apps.stores.models import Store
from apps.tasks.models import StaffTask


@pytest.fixture
def task_setup(db):
    """Create two stores, users across roles, products, and lot batches for task tests."""
    store_a = Store.objects.create(
        name="Task Market A",
        code="TASK-A",
        timezone="Europe/Istanbul",
        warning_days=7,
        critical_days=3,
        is_active=True,
    )
    store_b = Store.objects.create(
        name="Task Market B",
        code="TASK-B",
        timezone="Europe/Istanbul",
        warning_days=7,
        critical_days=3,
        is_active=True,
    )

    admin = User.objects.create_user(
        username="task_admin",
        password="StrongPassword123!",
        role=User.Role.ADMIN,
    )
    manager_a = User.objects.create_user(
        username="task_manager_a",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_a,
    )
    staff_a1 = User.objects.create_user(
        username="task_staff_a1",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
    )
    staff_a2 = User.objects.create_user(
        username="task_staff_a2",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
    )
    staff_b = User.objects.create_user(
        username="task_staff_b",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_b,
    )
    inactive_staff_a = User.objects.create_user(
        username="task_inactive_a",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
        is_active=False,
    )

    cat_a = Category.objects.create(store=store_a, name="Sut Urunleri")
    cat_b = Category.objects.create(store=store_b, name="Sut Urunleri")

    prod_a = Product.objects.create(
        store=store_a,
        category=cat_a,
        name="Yogurt 500g",
        barcode="8690000000011",
    )
    prod_b = Product.objects.create(
        store=store_b,
        category=cat_b,
        name="Kefir 250ml",
        barcode="8690000000022",
    )

    lot_a = LotBatch.objects.create(
        store=store_a,
        product=prod_a,
        lot_number="LOT-A1",
        expiration_date=date.today() + timedelta(days=3),
        initial_quantity=10,
        remaining_quantity=10,
        status=LotBatch.Status.CRITICAL,
    )
    lot_b = LotBatch.objects.create(
        store=store_b,
        product=prod_b,
        lot_number="LOT-B1",
        expiration_date=date.today() + timedelta(days=5),
        initial_quantity=15,
        remaining_quantity=15,
        status=LotBatch.Status.WARNING,
    )

    return {
        "store_a": store_a,
        "store_b": store_b,
        "admin": admin,
        "manager_a": manager_a,
        "staff_a1": staff_a1,
        "staff_a2": staff_a2,
        "staff_b": staff_b,
        "inactive_staff_a": inactive_staff_a,
        "lot_a": lot_a,
        "lot_b": lot_b,
    }


def _auth_client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_manager_can_assign_task_and_audit_is_recorded(task_setup):
    client = _auth_client(task_setup["manager_a"])
    url = reverse("staff-task-list-create")
    due_at = (datetime.now(UTC) + timedelta(hours=6)).isoformat()

    response = client.post(
        url,
        {
            "lot_batch": task_setup["lot_a"].id,
            "task_type": StaffTask.TaskType.PULL_FORWARD,
            "assigned_to": task_setup["staff_a1"].id,
            "note": "  On rafa cekilsin  ",
            "due_at": due_at,
        },
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["status"] == StaffTask.Status.PENDING
    assert data["store"] == task_setup["store_a"].id
    assert data["assigned_to"] == task_setup["staff_a1"].id
    assert data["assigned_by"] == task_setup["manager_a"].id
    assert data["note"] == "On rafa cekilsin"

    audit = AuditLog.objects.filter(
        action="TASK_CREATED",
        entity_type="StaffTask",
        entity_id=str(data["id"]),
    ).first()
    assert audit is not None
    assert audit.actor_id == task_setup["manager_a"].id
    assert audit.store_id == task_setup["store_a"].id


@pytest.mark.django_db
def test_staff_cannot_create_task(task_setup):
    client = _auth_client(task_setup["staff_a1"])
    url = reverse("staff-task-list-create")

    response = client.post(
        url,
        {
            "lot_batch": task_setup["lot_a"].id,
            "task_type": StaffTask.TaskType.CHECK_SHELF,
            "assigned_to": task_setup["staff_a1"].id,
        },
        format="json",
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_manager_cannot_assign_cross_store_lot_or_staff_or_inactive_user(task_setup):
    client = _auth_client(task_setup["manager_a"])
    url = reverse("staff-task-list-create")

    # Cross-store lot
    resp_lot = client.post(
        url,
        {
            "lot_batch": task_setup["lot_b"].id,
            "task_type": StaffTask.TaskType.CHECK_SHELF,
            "assigned_to": task_setup["staff_a1"].id,
        },
        format="json",
    )
    assert resp_lot.status_code == status.HTTP_400_BAD_REQUEST

    # Cross-store staff
    resp_staff = client.post(
        url,
        {
            "lot_batch": task_setup["lot_a"].id,
            "task_type": StaffTask.TaskType.CHECK_SHELF,
            "assigned_to": task_setup["staff_b"].id,
        },
        format="json",
    )
    assert resp_staff.status_code == status.HTTP_400_BAD_REQUEST

    # Inactive staff
    resp_inactive = client.post(
        url,
        {
            "lot_batch": task_setup["lot_a"].id,
            "task_type": StaffTask.TaskType.CHECK_SHELF,
            "assigned_to": task_setup["inactive_staff_a"].id,
        },
        format="json",
    )
    assert resp_inactive.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_staff_only_sees_and_completes_own_tasks(task_setup):
    task_a1 = StaffTask.objects.create(
        store=task_setup["store_a"],
        lot_batch=task_setup["lot_a"],
        task_type=StaffTask.TaskType.CHECK_SHELF,
        assigned_to=task_setup["staff_a1"],
        assigned_by=task_setup["manager_a"],
    )
    task_a2 = StaffTask.objects.create(
        store=task_setup["store_a"],
        lot_batch=task_setup["lot_a"],
        task_type=StaffTask.TaskType.REMOVE_FROM_SHELF,
        assigned_to=task_setup["staff_a2"],
        assigned_by=task_setup["manager_a"],
    )
    task_b = StaffTask.objects.create(
        store=task_setup["store_b"],
        lot_batch=task_setup["lot_b"],
        task_type=StaffTask.TaskType.CHECK_SHELF,
        assigned_to=task_setup["staff_b"],
        assigned_by=task_setup["admin"],
    )

    staff_client = _auth_client(task_setup["staff_a1"])

    # List only returns task_a1
    list_resp = staff_client.get(reverse("staff-task-list-create"))
    assert list_resp.status_code == status.HTTP_200_OK
    ids = [item["id"] for item in list_resp.json()["results"]]
    assert ids == [task_a1.id]

    # Detail on other staff's task in same store -> 403
    other_detail = staff_client.get(reverse("staff-task-detail", kwargs={"pk": task_a2.id}))
    assert other_detail.status_code == status.HTTP_403_FORBIDDEN

    # Detail on other store's task -> 403
    cross_store_detail = staff_client.get(reverse("staff-task-detail", kwargs={"pk": task_b.id}))
    assert cross_store_detail.status_code == status.HTTP_403_FORBIDDEN

    # Manager sees both tasks in store_a (not store_b)
    manager_client = _auth_client(task_setup["manager_a"])
    mgr_resp = manager_client.get(reverse("staff-task-list-create"))
    assert mgr_resp.status_code == status.HTTP_200_OK
    mgr_ids = {item["id"] for item in mgr_resp.json()["results"]}
    assert mgr_ids == {task_a1.id, task_a2.id}


@pytest.mark.django_db
def test_task_status_transitions_and_role_restrictions(task_setup):
    task = StaffTask.objects.create(
        store=task_setup["store_a"],
        lot_batch=task_setup["lot_a"],
        task_type=StaffTask.TaskType.PULL_FORWARD,
        assigned_to=task_setup["staff_a1"],
        assigned_by=task_setup["manager_a"],
    )

    staff1_client = _auth_client(task_setup["staff_a1"])
    staff2_client = _auth_client(task_setup["staff_a2"])
    status_url = reverse("staff-task-status", kwargs={"pk": task.id})

    # Another staff cannot transition someone else's task
    resp_other = staff2_client.post(
        status_url,
        {"status": StaffTask.Status.IN_PROGRESS},
        format="json",
    )
    assert resp_other.status_code == status.HTTP_403_FORBIDDEN

    # Staff cannot cancel a task
    resp_cancel = staff1_client.post(
        status_url,
        {"status": StaffTask.Status.CANCELLED},
        format="json",
    )
    assert resp_cancel.status_code == status.HTTP_403_FORBIDDEN

    # Staff starts own task: PENDING -> IN_PROGRESS
    resp_start = staff1_client.post(
        status_url,
        {"status": StaffTask.Status.IN_PROGRESS},
        format="json",
    )
    assert resp_start.status_code == status.HTTP_200_OK
    assert resp_start.json()["status"] == StaffTask.Status.IN_PROGRESS
    assert resp_start.json()["completed_at"] is None

    # Staff completes own task: IN_PROGRESS -> COMPLETED
    resp_complete = staff1_client.post(
        status_url,
        {"status": StaffTask.Status.COMPLETED, "note": "Kontrol edildi"},
        format="json",
    )
    assert resp_complete.status_code == status.HTTP_200_OK
    assert resp_complete.json()["status"] == StaffTask.Status.COMPLETED
    assert resp_complete.json()["completed_at"] is not None
    assert "Kontrol edildi" in resp_complete.json()["note"]

    # Terminal state cannot be transitioned again
    resp_reopen = _auth_client(task_setup["manager_a"]).post(
        status_url,
        {"status": StaffTask.Status.IN_PROGRESS},
        format="json",
    )
    assert resp_reopen.status_code == status.HTTP_400_BAD_REQUEST

    assert (
        AuditLog.objects.filter(
            action="TASK_STATUS_CHANGED",
            entity_type="StaffTask",
            entity_id=str(task.id),
        ).count()
        == 2
    )


@pytest.mark.django_db
def test_manager_can_cancel_store_task_and_filter_overdue(task_setup):
    overdue_task = StaffTask.objects.create(
        store=task_setup["store_a"],
        lot_batch=task_setup["lot_a"],
        task_type=StaffTask.TaskType.CHECK_SHELF,
        assigned_to=task_setup["staff_a1"],
        assigned_by=task_setup["manager_a"],
        due_at=datetime.now(UTC) - timedelta(hours=2),
    )
    future_task = StaffTask.objects.create(
        store=task_setup["store_a"],
        lot_batch=task_setup["lot_a"],
        task_type=StaffTask.TaskType.PULL_FORWARD,
        assigned_to=task_setup["staff_a2"],
        assigned_by=task_setup["manager_a"],
        due_at=datetime.now(UTC) + timedelta(hours=5),
    )

    manager_client = _auth_client(task_setup["manager_a"])
    overdue_resp = manager_client.get(reverse("staff-task-list-create"), {"overdue": "true"})
    assert overdue_resp.status_code == status.HTTP_200_OK
    overdue_ids = [item["id"] for item in overdue_resp.json()["results"]]
    assert overdue_ids == [overdue_task.id]

    cancel_resp = manager_client.post(
        reverse("staff-task-status", kwargs={"pk": future_task.id}),
        {"status": StaffTask.Status.CANCELLED},
        format="json",
    )
    assert cancel_resp.status_code == status.HTTP_200_OK
    assert cancel_resp.json()["status"] == StaffTask.Status.CANCELLED


@pytest.mark.django_db
def test_task_list_query_count_is_bounded(task_setup, django_assert_num_queries):
    for idx in range(5):
        StaffTask.objects.create(
            store=task_setup["store_a"],
            lot_batch=task_setup["lot_a"],
            task_type=StaffTask.TaskType.CHECK_SHELF,
            assigned_to=task_setup["staff_a1"],
            assigned_by=task_setup["manager_a"],
            note=f"Task {idx}",
        )

    client = _auth_client(task_setup["staff_a1"])
    url = reverse("staff-task-list-create")

    # 1 count query + 1 select_related list query (plus possible savepoint/auth)
    with django_assert_num_queries(2):
        resp = client.get(url)
    assert resp.status_code == status.HTTP_200_OK
    assert resp.json()["count"] == 5
