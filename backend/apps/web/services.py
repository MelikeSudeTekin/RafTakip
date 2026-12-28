"""Aggregation and query helpers for the RafTakip web panel."""

from __future__ import annotations

from dataclasses import dataclass

from django.db.models import Q, QuerySet, Sum

from apps.accounts.models import User
from apps.accounts.permissions import filter_queryset_by_store
from apps.catalog.models import Category
from apps.inventory.models import ExpiryAlert, LotBatch
from apps.stores.models import Store
from apps.tasks.models import StaffTask
from apps.tasks.services import get_scoped_tasks_queryset

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


@dataclass(frozen=True)
class DashboardKPIs:
    """Summary metrics for the manager dashboard."""

    critical_count: int
    warning_count: int
    expired_count: int
    open_tasks_count: int
    active_stock_units: int
    unacknowledged_alerts_count: int


def resolve_user_store(user: User, store_id: int | None = None) -> Store | None:
    """Resolve the active target store for a web user."""
    if user.role == User.Role.ADMIN:
        if store_id:
            return Store.objects.filter(id=store_id, is_active=True).first()
        return Store.objects.filter(is_active=True).order_by("id").first()
    if user.store_id and user.store and user.store.is_active:
        return user.store
    return None


def get_dashboard_kpis(user: User) -> DashboardKPIs:
    """Compute store-scoped KPIs for the manager web dashboard."""
    lots_qs = filter_queryset_by_store(LotBatch.objects.all(), user)
    alerts_qs = filter_queryset_by_store(ExpiryAlert.objects.all(), user)
    tasks_qs = get_scoped_tasks_queryset(user)

    active_stock = (
        lots_qs.filter(remaining_quantity__gt=0)
        .exclude(status__in=[LotBatch.Status.EXPIRED, LotBatch.Status.QUARANTINED])
        .aggregate(total=Sum("remaining_quantity"))["total"]
        or 0
    )

    return DashboardKPIs(
        critical_count=lots_qs.filter(
            status=LotBatch.Status.CRITICAL, remaining_quantity__gt=0
        ).count(),
        warning_count=lots_qs.filter(
            status=LotBatch.Status.WARNING, remaining_quantity__gt=0
        ).count(),
        expired_count=lots_qs.filter(
            status=LotBatch.Status.EXPIRED, remaining_quantity__gt=0
        ).count(),
        open_tasks_count=tasks_qs.filter(
            status__in=[StaffTask.Status.PENDING, StaffTask.Status.IN_PROGRESS]
        ).count(),
        active_stock_units=int(active_stock),
        unacknowledged_alerts_count=alerts_qs.filter(is_acknowledged=False).count(),
    )


def get_filtered_alerts(
    user: User,
    *,
    level: str = "",
    acknowledged: str = "",
    category_id: str = "",
    query: str = "",
) -> QuerySet[ExpiryAlert]:
    """Return store-scoped ExpiryAlert queryset filtered by level, status, category, and search."""
    qs = filter_queryset_by_store(
        ExpiryAlert.objects.select_related(
            "store",
            "lot_batch",
            "lot_batch__product",
            "lot_batch__product__category",
            "acknowledged_by",
        ),
        user,
    )
    if level in {c[0] for c in ExpiryAlert.AlertLevel.choices}:
        qs = qs.filter(alert_level=level)
    if acknowledged == "open":
        qs = qs.filter(is_acknowledged=False)
    elif acknowledged == "acked":
        qs = qs.filter(is_acknowledged=True)
    if category_id.isdigit():
        qs = qs.filter(lot_batch__product__category_id=int(category_id))
    if query:
        q = query.strip()
        qs = qs.filter(
            Q(lot_batch__product__name__icontains=q)
            | Q(lot_batch__product__barcode__icontains=q)
            | Q(lot_batch__lot_number__icontains=q)
        )
    return qs.order_by("is_acknowledged", "days_remaining", "-alert_date", "-id")


def get_filtered_lots(
    user: User,
    *,
    status: str = "",
    category_id: str = "",
    query: str = "",
    sort: str = "fefo",
) -> QuerySet[LotBatch]:
    """Return store-scoped LotBatch queryset with filtering and deterministic sorting."""
    qs = filter_queryset_by_store(
        LotBatch.objects.select_related("store", "product", "product__category"),
        user,
    )
    if status in {c[0] for c in LotBatch.Status.choices}:
        qs = qs.filter(status=status)
    if category_id.isdigit():
        qs = qs.filter(product__category_id=int(category_id))
    if query:
        q = query.strip()
        qs = qs.filter(
            Q(product__name__icontains=q)
            | Q(product__barcode__icontains=q)
            | Q(lot_number__icontains=q)
        )

    sort_map = {
        "fefo": ("expiration_date", "received_at", "id"),
        "-exp": ("-expiration_date", "id"),
        "qty": ("remaining_quantity", "expiration_date", "id"),
        "-qty": ("-remaining_quantity", "expiration_date", "id"),
    }
    return qs.order_by(*sort_map.get(sort, sort_map["fefo"]))


def get_filtered_tasks(
    user: User,
    *,
    status: str = "",
    task_type: str = "",
    query: str = "",
) -> QuerySet[StaffTask]:
    """Return role- and store-scoped StaffTask queryset with optional filters."""
    qs = get_scoped_tasks_queryset(user)
    if status in {c[0] for c in StaffTask.Status.choices}:
        qs = qs.filter(status=status)
    if task_type in {c[0] for c in StaffTask.TaskType.choices}:
        qs = qs.filter(task_type=task_type)
    if query:
        q = query.strip()
        qs = qs.filter(
            Q(lot_batch__product__name__icontains=q)
            | Q(lot_batch__product__barcode__icontains=q)
            | Q(lot_batch__lot_number__icontains=q)
            | Q(assigned_to__username__icontains=q)
        )
    return qs.order_by("status", "due_at", "-created_at", "-id")


def get_store_categories(user: User) -> QuerySet[Category]:
    """Return active categories scoped to the user's store."""
    return filter_queryset_by_store(
        Category.objects.filter(is_active=True),
        user,
    ).order_by("name", "id")


def sanitize_csv_cell(value: object) -> str:
    """Escape values starting with formula characters to prevent CSV injection."""
    text = "" if value is None else str(value)
    if text and text[0] in _CSV_FORMULA_PREFIXES:
        return f"'{text}"
    return text
