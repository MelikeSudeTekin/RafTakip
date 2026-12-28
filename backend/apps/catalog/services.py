"""Business logic services for RafTakip product catalog."""

from __future__ import annotations

import re

from django.db import IntegrityError, transaction
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.audit.services import record_audit_log
from apps.catalog.models import Category, Product
from apps.stores.models import Store

BARCODE_PATTERN = re.compile(r"^[A-Z0-9]{3,64}$")


def normalize_text(value: str) -> str:
    """Trim surrounding whitespace and collapse internal whitespace runs."""
    return " ".join(value.split())


def normalize_barcode(raw_barcode: str) -> str:
    """Normalize and validate a product barcode.

    Strips whitespace and hyphens, uppercases alphanumeric characters, and
    enforces length (3-64) and allowed character set (A-Z, 0-9).
    """
    if raw_barcode is None:
        raise ValidationError({"barcode": "Barkod zorunludur."})

    cleaned = re.sub(r"[\s-]+", "", str(raw_barcode)).upper()
    if not cleaned:
        raise ValidationError({"barcode": "Barkod boş olamaz."})
    if not BARCODE_PATTERN.match(cleaned):
        raise ValidationError(
            {
                "barcode": (
                    "Barkod yalnızca harf ve rakamlardan oluşmalı ve 3-64 karakter "
                    "uzunluğunda olmalıdır."
                )
            }
        )
    return cleaned


def resolve_target_store(actor: User, store: Store | None = None) -> Store:
    """Resolve and validate the target store for catalog write operations."""
    if actor.role == User.Role.ADMIN:
        if store is None:
            raise ValidationError({"store": "ADMIN kullanıcıları için mağaza zorunludur."})
        if not store.is_active:
            raise ValidationError({"store": "Pasif bir mağazada katalog işlemi yapılamaz."})
        return store

    if not actor.store_id or not actor.store or not actor.store.is_active:
        raise PermissionDenied("Aktif bir mağaza atamanız bulunmuyor.")
    if store is not None and store.id != actor.store_id:
        raise PermissionDenied("Başka bir mağaza için işlem yapamazsınız.")
    return actor.store


@transaction.atomic
def create_category(
    *,
    actor: User,
    name: str,
    store: Store | None = None,
    is_active: bool = True,
) -> Category:
    """Create a store-scoped product category."""
    target_store = resolve_target_store(actor, store)
    normalized_name = normalize_text(name)
    if not normalized_name:
        raise ValidationError({"name": "Kategori adı boş olamaz."})

    existing_names = Category.objects.filter(store=target_store).values_list("name", flat=True)
    if any(existing.casefold() == normalized_name.casefold() for existing in existing_names):
        raise ValidationError(
            {"name": "Bu mağazada aynı ada sahip bir kategori zaten mevcut."}
        )

    try:
        category = Category.objects.create(
            store=target_store,
            name=normalized_name,
            is_active=is_active,
        )
    except IntegrityError as exc:
        raise ValidationError(
            {"name": "Bu mağazada aynı ada sahip bir kategori zaten mevcut."}
        ) from exc

    record_audit_log(
        store=target_store,
        actor=actor,
        action="CATEGORY_CREATED",
        entity_type="Category",
        entity_id=category.pk,
        metadata={"name": category.name, "is_active": category.is_active},
    )
    return category


@transaction.atomic
def update_category(
    category: Category,
    *,
    name: str | None = None,
    is_active: bool | None = None,
    actor: User | None = None,
) -> Category:
    """Update a category's name or active status."""
    changed_fields: list[str] = []
    if name is not None:
        normalized_name = normalize_text(name)
        if not normalized_name:
            raise ValidationError({"name": "Kategori adı boş olamaz."})
        existing_names = (
            Category.objects.filter(store=category.store)
            .exclude(pk=category.pk)
            .values_list("name", flat=True)
        )
        if any(existing.casefold() == normalized_name.casefold() for existing in existing_names):
            raise ValidationError(
                {"name": "Bu mağazada aynı ada sahip bir kategori zaten mevcut."}
            )
        if normalized_name != category.name:
            changed_fields.append("name")
            category.name = normalized_name

    if is_active is not None and is_active != category.is_active:
        changed_fields.append("is_active")
        category.is_active = is_active

    try:
        category.save()
    except IntegrityError as exc:
        raise ValidationError(
            {"name": "Bu mağazada aynı ada sahip bir kategori zaten mevcut."}
        ) from exc

    record_audit_log(
        store=category.store,
        actor=actor,
        action="CATEGORY_UPDATED",
        entity_type="Category",
        entity_id=category.pk,
        metadata={
            "name": category.name,
            "is_active": category.is_active,
            "changed_fields": changed_fields,
        },
    )
    return category


@transaction.atomic
def deactivate_category(category: Category, *, actor: User | None = None) -> Category:
    """Soft-deactivate a category instead of hard-deleting it."""
    if category.is_active:
        category.is_active = False
        category.save(update_fields=["is_active", "updated_at"])
        record_audit_log(
            store=category.store,
            actor=actor,
            action="CATEGORY_DEACTIVATED",
            entity_type="Category",
            entity_id=category.pk,
            metadata={"name": category.name},
        )
    return category


@transaction.atomic
def create_product(
    *,
    actor: User,
    category: Category,
    barcode: str,
    name: str,
    sku: str = "",
    unit: str = "adet",
    store: Store | None = None,
    is_active: bool = True,
) -> Product:
    """Create a store-scoped product with normalized barcode and category check."""
    target_store = resolve_target_store(actor, store)
    if category.store_id != target_store.id:
        raise ValidationError({"category": "Seçilen kategori bu mağazaya ait değil."})
    if not category.is_active:
        raise ValidationError({"category": "Pasif bir kategoriye ürün eklenemez."})

    normalized_barcode = normalize_barcode(barcode)
    normalized_name = normalize_text(name)
    normalized_sku = normalize_text(sku)
    normalized_unit = normalize_text(unit) or "adet"

    if not normalized_name:
        raise ValidationError({"name": "Ürün adı boş olamaz."})

    if Product.objects.filter(store=target_store, barcode=normalized_barcode).exists():
        raise ValidationError(
            {"barcode": "Bu mağazada aynı barkoda sahip bir ürün zaten mevcut."}
        )

    try:
        product = Product.objects.create(
            store=target_store,
            category=category,
            barcode=normalized_barcode,
            name=normalized_name,
            sku=normalized_sku,
            unit=normalized_unit,
            is_active=is_active,
        )
    except IntegrityError as exc:
        raise ValidationError(
            {"barcode": "Bu mağazada aynı barkoda sahip bir ürün zaten mevcut."}
        ) from exc

    record_audit_log(
        store=target_store,
        actor=actor,
        action="PRODUCT_CREATED",
        entity_type="Product",
        entity_id=product.pk,
        metadata={
            "barcode": product.barcode,
            "name": product.name,
            "category_id": product.category_id,
            "is_active": product.is_active,
        },
    )
    return product


@transaction.atomic
def update_product(
    product: Product,
    *,
    category: Category | None = None,
    barcode: str | None = None,
    name: str | None = None,
    sku: str | None = None,
    unit: str | None = None,
    is_active: bool | None = None,
    actor: User | None = None,
) -> Product:
    """Update product attributes while preserving store-level barcode uniqueness."""
    changed_fields: list[str] = []
    if category is not None and category.pk != product.category_id:
        if category.store_id != product.store_id:
            raise ValidationError({"category": "Seçilen kategori bu mağazaya ait değil."})
        if not category.is_active:
            raise ValidationError({"category": "Pasif bir kategoriye ürün taşınamaz."})
        changed_fields.append("category_id")
        product.category = category

    if barcode is not None:
        normalized_barcode = normalize_barcode(barcode)
        duplicate = (
            Product.objects.filter(store_id=product.store_id, barcode=normalized_barcode)
            .exclude(pk=product.pk)
            .exists()
        )
        if duplicate:
            raise ValidationError(
                {"barcode": "Bu mağazada aynı barkoda sahip bir ürün zaten mevcut."}
            )
        if normalized_barcode != product.barcode:
            changed_fields.append("barcode")
            product.barcode = normalized_barcode

    if name is not None:
        normalized_name = normalize_text(name)
        if not normalized_name:
            raise ValidationError({"name": "Ürün adı boş olamaz."})
        if normalized_name != product.name:
            changed_fields.append("name")
            product.name = normalized_name

    if sku is not None:
        normalized_sku = normalize_text(sku)
        if normalized_sku != product.sku:
            changed_fields.append("sku")
            product.sku = normalized_sku

    if unit is not None:
        normalized_unit = normalize_text(unit)
        if not normalized_unit:
            raise ValidationError({"unit": "Birim boş olamaz."})
        if normalized_unit != product.unit:
            changed_fields.append("unit")
            product.unit = normalized_unit

    if is_active is not None and is_active != product.is_active:
        changed_fields.append("is_active")
        product.is_active = is_active

    try:
        product.save()
    except IntegrityError as exc:
        raise ValidationError(
            {"barcode": "Bu mağazada aynı barkoda sahip bir ürün zaten mevcut."}
        ) from exc

    record_audit_log(
        store=product.store,
        actor=actor,
        action="PRODUCT_UPDATED",
        entity_type="Product",
        entity_id=product.pk,
        metadata={
            "barcode": product.barcode,
            "name": product.name,
            "is_active": product.is_active,
            "changed_fields": changed_fields,
        },
    )
    return product


@transaction.atomic
def deactivate_product(product: Product, *, actor: User | None = None) -> Product:
    """Soft-deactivate a product instead of hard-deleting it."""
    if product.is_active:
        product.is_active = False
        product.save(update_fields=["is_active", "updated_at"])
        record_audit_log(
            store=product.store,
            actor=actor,
            action="PRODUCT_DEACTIVATED",
            entity_type="Product",
            entity_id=product.pk,
            metadata={"barcode": product.barcode, "name": product.name},
        )
    return product


def lookup_product_by_barcode(
    *,
    actor: User,
    raw_barcode: str,
    store_id: int | None = None,
    include_inactive: bool = False,
) -> Product:
    """Find a product by normalized barcode within the actor's accessible store."""
    normalized_barcode = normalize_barcode(raw_barcode)

    queryset = Product.objects.select_related("store", "category").filter(
        barcode=normalized_barcode
    )
    if not include_inactive:
        queryset = queryset.filter(is_active=True)

    if actor.role == User.Role.ADMIN:
        if store_id is not None:
            queryset = queryset.filter(store_id=store_id)
        else:
            matches = list(queryset[:2])
            if not matches:
                raise NotFound("Barkoda ait ürün bulunamadı.")
            if len(matches) > 1:
                raise ValidationError(
                    {
                        "store_id": (
                            "Birden fazla mağazada aynı barkod bulundu; "
                            "lütfen store_id belirtin."
                        )
                    }
                )
            return matches[0]
    else:
        if not actor.store_id:
            raise PermissionDenied("Aktif bir mağaza atamanız bulunmuyor.")
        queryset = queryset.filter(store_id=actor.store_id)

    product = queryset.first()
    if product is None:
        raise NotFound("Barkoda ait ürün bulunamadı.")
    return product
