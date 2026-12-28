"""Tests for Phase 04 catalog CRUD, barcode normalization, uniqueness, and search."""

from __future__ import annotations

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.stores.models import Store


@pytest.fixture
def catalog_setup(db):
    """Create two active stores and users across ADMIN, MANAGER, and STAFF roles."""
    store_a = Store.objects.create(name="Market A", code="MKT-A", is_active=True)
    store_b = Store.objects.create(name="Market B", code="MKT-B", is_active=True)

    admin = User.objects.create_user(
        username="cat_admin",
        password="StrongPassword123!",
        role=User.Role.ADMIN,
    )
    manager_a = User.objects.create_user(
        username="cat_manager_a",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_a,
    )
    staff_a = User.objects.create_user(
        username="cat_staff_a",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
    )
    manager_b = User.objects.create_user(
        username="cat_manager_b",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_b,
    )

    cat_dairy_a = Category.objects.create(store=store_a, name="Süt Ürünleri")
    cat_snack_a = Category.objects.create(store=store_a, name="Atıştırmalık")
    cat_dairy_b = Category.objects.create(store=store_b, name="Süt Ürünleri")

    return {
        "store_a": store_a,
        "store_b": store_b,
        "admin": admin,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "manager_b": manager_b,
        "cat_dairy_a": cat_dairy_a,
        "cat_snack_a": cat_snack_a,
        "cat_dairy_b": cat_dairy_b,
    }


@pytest.mark.django_db
def test_catalog_auth_and_role_permissions(catalog_setup):
    client = APIClient()
    cat_url = reverse("catalog-category-list-create")
    prod_url = reverse("catalog-product-list-create")

    # Unauthenticated requests are rejected
    assert client.get(cat_url).status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get(prod_url).status_code == status.HTTP_401_UNAUTHORIZED

    # STAFF can read own store catalog, but cannot write
    client.force_authenticate(user=catalog_setup["staff_a"])
    assert client.get(cat_url).status_code == status.HTTP_200_OK
    assert client.get(prod_url).status_code == status.HTTP_200_OK

    create_cat = client.post(cat_url, {"name": "İçecek"}, format="json")
    assert create_cat.status_code == status.HTTP_403_FORBIDDEN

    create_prod = client.post(
        prod_url,
        {
            "category": catalog_setup["cat_dairy_a"].id,
            "barcode": "8690000000011",
            "name": "Tam Yağlı Süt",
        },
        format="json",
    )
    assert create_prod.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_category_crud_normalization_and_store_isolation(catalog_setup):
    client = APIClient()
    client.force_authenticate(user=catalog_setup["manager_a"])
    list_url = reverse("catalog-category-list-create")

    # Create category with extra spaces -> normalized
    res = client.post(list_url, {"name": "  Kahvaltılık   Ürünler  "}, format="json")
    assert res.status_code == status.HTTP_201_CREATED
    assert res.data["name"] == "Kahvaltılık Ürünler"
    assert res.data["store"] == catalog_setup["store_a"].id
    cat_id = res.data["id"]

    # Case-insensitive duplicate in same store is rejected
    dup = client.post(list_url, {"name": "kahvaltılık ürünler"}, format="json")
    assert dup.status_code == status.HTTP_400_BAD_REQUEST
    assert "name" in dup.data

    # Manager A cannot view or modify Store B category
    detail_b_url = reverse(
        "catalog-category-detail", kwargs={"pk": catalog_setup["cat_dairy_b"].id}
    )
    assert client.get(detail_b_url).status_code == status.HTTP_403_FORBIDDEN
    assert client.patch(detail_b_url, {"name": "Hack"}, format="json").status_code == (
        status.HTTP_403_FORBIDDEN
    )

    # Manager A can update and soft-deactivate own category
    detail_a_url = reverse("catalog-category-detail", kwargs={"pk": cat_id})
    upd = client.patch(detail_a_url, {"name": "Kahvaltılık"}, format="json")
    assert upd.status_code == status.HTTP_200_OK
    assert upd.data["name"] == "Kahvaltılık"

    delete_res = client.delete(detail_a_url)
    assert delete_res.status_code == status.HTTP_204_NO_CONTENT
    assert Category.objects.get(pk=cat_id).is_active is False


@pytest.mark.django_db
def test_product_barcode_normalization_uniqueness_and_validation(catalog_setup):
    client = APIClient()
    prod_url = reverse("catalog-product-list-create")

    client.force_authenticate(user=catalog_setup["manager_a"])

    # Create product with spaced/hyphenated barcode -> normalized
    res = client.post(
        prod_url,
        {
            "category": catalog_setup["cat_dairy_a"].id,
            "barcode": " 869-0123 456789 ",
            "name": "  Günlük Süt 1L ",
            "sku": " SUT-1L ",
            "unit": " litre ",
        },
        format="json",
    )
    assert res.status_code == status.HTTP_201_CREATED
    assert res.data["barcode"] == "8690123456789"
    assert res.data["name"] == "Günlük Süt 1L"
    assert res.data["sku"] == "SUT-1L"
    assert res.data["unit"] == "litre"

    # Duplicate barcode in same store (even with different formatting) is rejected
    dup_res = client.post(
        prod_url,
        {
            "category": catalog_setup["cat_snack_a"].id,
            "barcode": "8690123456789",
            "name": "Başka Ürün",
        },
        format="json",
    )
    assert dup_res.status_code == status.HTTP_400_BAD_REQUEST
    assert "barcode" in dup_res.data

    # Invalid barcodes are rejected
    for bad_barcode in ("12", "   ", "869*0123!"):
        bad_res = client.post(
            prod_url,
            {
                "category": catalog_setup["cat_dairy_a"].id,
                "barcode": bad_barcode,
                "name": "Geçersiz Barkodlu Ürün",
            },
            format="json",
        )
        assert bad_res.status_code == status.HTTP_400_BAD_REQUEST
        assert "barcode" in bad_res.data

    # Cross-store category assignment is rejected
    cross_cat = client.post(
        prod_url,
        {
            "category": catalog_setup["cat_dairy_b"].id,
            "barcode": "8690999888777",
            "name": "Yanlış Kategori",
        },
        format="json",
    )
    assert cross_cat.status_code == status.HTTP_400_BAD_REQUEST
    assert "category" in cross_cat.data

    # Same barcode IS allowed in Store B
    client.force_authenticate(user=catalog_setup["manager_b"])
    res_b = client.post(
        prod_url,
        {
            "category": catalog_setup["cat_dairy_b"].id,
            "barcode": "8690123456789",
            "name": "Günlük Süt 1L (B)",
        },
        format="json",
    )
    assert res_b.status_code == status.HTTP_201_CREATED
    assert res_b.data["store"] == catalog_setup["store_b"].id


@pytest.mark.django_db
def test_product_search_filtering_and_barcode_lookup(catalog_setup, django_assert_num_queries):
    store_a = catalog_setup["store_a"]
    store_b = catalog_setup["store_b"]
    cat_dairy_a = catalog_setup["cat_dairy_a"]
    cat_snack_a = catalog_setup["cat_snack_a"]

    p1 = Product.objects.create(
        store=store_a,
        category=cat_dairy_a,
        barcode="8691111222333",
        name="Kaşar Peyniri 400g",
        sku="PEY-400",
    )
    Product.objects.create(
        store=store_a,
        category=cat_snack_a,
        barcode="8694444555666",
        name="Bitter Çikolata",
        sku="CIK-01",
    )
    Product.objects.create(
        store=store_a,
        category=cat_snack_a,
        barcode="8697777888999",
        name="Pasif Ürün",
        is_active=False,
    )
    Product.objects.create(
        store=store_b,
        category=catalog_setup["cat_dairy_b"],
        barcode="8691111222333",
        name="Store B Kaşar",
    )

    client = APIClient()
    client.force_authenticate(user=catalog_setup["staff_a"])
    prod_url = reverse("catalog-product-list-create")

    # List is paginated and store-isolated (3 products in Store A, not Store B's)
    with django_assert_num_queries(2):
        res = client.get(prod_url)
    assert res.status_code == status.HTTP_200_OK
    assert res.data["count"] == 3

    # Search by hyphenated barcode finds normalized match
    search_barcode = client.get(prod_url, {"search": "869-1111"})
    assert search_barcode.status_code == status.HTTP_200_OK
    assert [item["id"] for item in search_barcode.data["results"]] == [p1.id]

    # Search by name + category + is_active filter
    search_name = client.get(
        prod_url, {"search": "Çikolata", "category": cat_snack_a.id, "is_active": "true"}
    )
    assert search_name.status_code == status.HTTP_200_OK
    assert len(search_name.data["results"]) == 1
    assert search_name.data["results"][0]["sku"] == "CIK-01"

    # Barcode lookup endpoint normalizes input and returns Store A's product
    lookup_url = reverse("catalog-product-lookup")
    lookup_res = client.get(lookup_url, {"barcode": " 869 1111-222333 "})
    assert lookup_res.status_code == status.HTTP_200_OK
    assert lookup_res.data["id"] == p1.id
    assert lookup_res.data["category_name"] == "Süt Ürünleri"

    # Inactive product is not returned by default lookup
    inactive_lookup = client.get(lookup_url, {"barcode": "8697777888999"})
    assert inactive_lookup.status_code == status.HTTP_404_NOT_FOUND

    # Missing barcode query param returns 400
    missing_param = client.get(lookup_url)
    assert missing_param.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_admin_can_create_and_lookup_with_store_scope(catalog_setup):
    client = APIClient()
    client.force_authenticate(user=catalog_setup["admin"])
    cat_url = reverse("catalog-category-list-create")
    prod_url = reverse("catalog-product-list-create")
    lookup_url = reverse("catalog-product-lookup")

    # ADMIN must specify store when creating category
    missing_store = client.post(cat_url, {"name": "Fırın"}, format="json")
    assert missing_store.status_code == status.HTTP_400_BAD_REQUEST

    ok_cat = client.post(
        cat_url,
        {"store": catalog_setup["store_b"].id, "name": "Fırın"},
        format="json",
    )
    assert ok_cat.status_code == status.HTTP_201_CREATED

    ok_prod = client.post(
        prod_url,
        {
            "store": catalog_setup["store_b"].id,
            "category": ok_cat.data["id"],
            "barcode": "int-001",
            "name": "Ekşi Mayalı Ekmek",
        },
        format="json",
    )
    assert ok_prod.status_code == status.HTTP_201_CREATED
    assert ok_prod.data["barcode"] == "INT001"

    lookup = client.get(lookup_url, {"barcode": "int 001", "store_id": catalog_setup["store_b"].id})
    assert lookup.status_code == status.HTTP_200_OK
    assert lookup.data["id"] == ok_prod.data["id"]
