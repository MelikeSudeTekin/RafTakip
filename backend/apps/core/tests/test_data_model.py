"""Model, relationship, and database constraint tests for Phase 02."""

from datetime import date, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.catalog.models import Category, Product
from apps.inventory.models import LotBatch, StockMovement
from apps.stores.models import Store
from apps.tasks.models import StaffTask

User = get_user_model()


@pytest.fixture
def store(db: None) -> Store:
    """Create a default active store."""
    return Store.objects.create(name="Merkez Market", code="MRK01")


@pytest.fixture
def manager(store: Store) -> User:
    """Create a store manager user."""
    return User.objects.create_user(
        username="manager1",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store,
    )


@pytest.fixture
def staff(store: Store) -> User:
    """Create a store staff user."""
    return User.objects.create_user(
        username="staff1",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store,
    )


@pytest.fixture
def product(store: Store) -> Product:
    """Create a category and product in the default store."""
    category = Category.objects.create(store=store, name="Süt Ürünleri")
    return Product.objects.create(
        store=store,
        category=category,
        barcode="8690000000012",
        name="Tam Yağlı Süt 1L",
        unit="adet",
    )


@pytest.mark.django_db
def test_store_defaults_and_constraints(store: Store) -> None:
    """Store uses expected defaults and enforces threshold constraints."""
    assert store.timezone == "Europe/Istanbul"
    assert store.warning_days == 7
    assert store.critical_days == 3

    with pytest.raises(IntegrityError), transaction.atomic():
        Store.objects.create(name="Dup", code="MRK01")

    with pytest.raises(IntegrityError), transaction.atomic():
        Store.objects.create(name="Bad Crit", code="BAD01", critical_days=0, warning_days=5)

    with pytest.raises(IntegrityError), transaction.atomic():
        Store.objects.create(name="Bad Warn", code="BAD02", critical_days=5, warning_days=3)


@pytest.mark.django_db
def test_user_password_hash_and_store_protect(store: Store, manager: User) -> None:
    """User hashes passwords and prevents deleting a store with assigned users."""
    assert manager.password != "StrongPassword123!"
    assert manager.check_password("StrongPassword123!")
    assert manager.role == User.Role.MANAGER

    with pytest.raises(ProtectedError):
        store.delete()


@pytest.mark.django_db
def test_category_and_product_uniqueness_per_store(store: Store, product: Product) -> None:
    """Category names and product barcodes are unique per store, not globally."""
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(store=store, name="Süt Ürünleri")

    with pytest.raises(IntegrityError), transaction.atomic():
        Product.objects.create(
            store=store,
            category=product.category,
            barcode="8690000000012",
            name="Başka Ürün",
        )

    other_store = Store.objects.create(name="Şube 2", code="SUB02")
    other_cat = Category.objects.create(store=other_store, name="Süt Ürünleri")
    other_prod = Product.objects.create(
        store=other_store,
        category=other_cat,
        barcode="8690000000012",
        name="Tam Yağlı Süt 1L",
    )
    assert other_prod.id != product.id


@pytest.mark.django_db
def test_lot_batch_constraints_and_fefo_ordering(
    store: Store, product: Product, manager: User
) -> None:
    """LotBatch enforces quantity/uniqueness constraints and deterministic FEFO order."""
    today = date.today()
    now = timezone.now()

    lot_later = LotBatch.objects.create(
        store=store,
        product=product,
        lot_number="LOT-B",
        expiration_date=today + timedelta(days=10),
        received_at=now,
        initial_quantity=20,
        remaining_quantity=20,
        created_by=manager,
    )
    lot_sooner_2 = LotBatch.objects.create(
        store=store,
        product=product,
        lot_number="LOT-A2",
        expiration_date=today + timedelta(days=5),
        received_at=now + timedelta(hours=1),
        initial_quantity=10,
        remaining_quantity=10,
        created_by=manager,
    )
    lot_sooner_1 = LotBatch.objects.create(
        store=store,
        product=product,
        lot_number="LOT-A1",
        expiration_date=today + timedelta(days=5),
        received_at=now,
        initial_quantity=10,
        remaining_quantity=10,
        created_by=manager,
    )

    ordered_ids = list(LotBatch.objects.filter(product=product).values_list("id", flat=True))
    assert ordered_ids == [lot_sooner_1.id, lot_sooner_2.id, lot_later.id]

    with pytest.raises(IntegrityError), transaction.atomic():
        LotBatch.objects.create(
            store=store,
            product=product,
            lot_number="LOT-A1",
            expiration_date=today + timedelta(days=5),
            initial_quantity=5,
            remaining_quantity=5,
        )

    with pytest.raises(IntegrityError), transaction.atomic():
        LotBatch.objects.create(
            store=store,
            product=product,
            lot_number="LOT-ZERO",
            expiration_date=today + timedelta(days=5),
            initial_quantity=0,
            remaining_quantity=0,
        )

    with pytest.raises(IntegrityError), transaction.atomic():
        LotBatch.objects.create(
            store=store,
            product=product,
            lot_number="LOT-OVER",
            expiration_date=today + timedelta(days=5),
            initial_quantity=5,
            remaining_quantity=6,
        )


@pytest.mark.django_db
def test_stock_movement_and_staff_task_relations(
    store: Store, product: Product, manager: User, staff: User
) -> None:
    """StockMovement enforces positive quantities and StaffTask links lot and users."""
    lot = LotBatch.objects.create(
        store=store,
        product=product,
        lot_number="LOT-100",
        expiration_date=date.today() + timedelta(days=3),
        initial_quantity=15,
        remaining_quantity=15,
        status=LotBatch.Status.CRITICAL,
        created_by=manager,
    )

    movement = StockMovement.objects.create(
        store=store,
        lot_batch=lot,
        movement_type=StockMovement.MovementType.INTAKE,
        quantity=15,
        reason="Mal kabul",
        performed_by=manager,
    )
    assert movement.lot_batch == lot

    with pytest.raises(IntegrityError), transaction.atomic():
        StockMovement.objects.create(
            store=store,
            lot_batch=lot,
            movement_type=StockMovement.MovementType.FEFO_OUT,
            quantity=0,
            performed_by=staff,
        )

    task = StaffTask.objects.create(
        store=store,
        lot_batch=lot,
        task_type=StaffTask.TaskType.PULL_FORWARD,
        assigned_to=staff,
        assigned_by=manager,
        note="SKT 3 gün kaldı, öne al.",
    )
    assert task.status == StaffTask.Status.PENDING
    assert lot.staff_tasks.count() == 1


@pytest.mark.django_db
def test_audit_log_is_append_only(store: Store, manager: User) -> None:
    """AuditLog records cannot be updated or deleted once created."""
    entry = AuditLog.objects.create(
        store=store,
        actor=manager,
        action="LOT_CREATED",
        entity_type="LotBatch",
        entity_id="1",
        metadata={"lot_number": "LOT-100"},
    )

    entry.action = "TAMPERED"
    with pytest.raises(ValueError, match="immutable"):
        entry.save()

    with pytest.raises(ValueError, match="immutable"):
        entry.delete()

    with pytest.raises(ValueError, match="immutable"):
        AuditLog.objects.filter(pk=entry.pk).update(action="TAMPERED")

    with pytest.raises(ValueError, match="immutable"):
        AuditLog.objects.filter(pk=entry.pk).delete()
