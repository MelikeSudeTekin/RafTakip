"""Business logic services for RafTakip operational staff tasks."""

from __future__ import annotations

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.accounts.permissions import filter_queryset_by_store
from apps.audit.services import record_audit_log
from apps.catalog.services import normalize_text, resolve_target_store
from apps.inventory.models import LotBatch
from apps.notifications.models import Notification
from apps.notifications.services import dispatch_notification
from apps.stores.models import Store
from apps.tasks.models import StaffTask

ALLOWED_TASK_TRANSITIONS: dict[str, frozenset[str]] = {
    StaffTask.Status.PENDING: frozenset(
        {
            StaffTask.Status.IN_PROGRESS,
            StaffTask.Status.COMPLETED,
            StaffTask.Status.CANCELLED,
        }
    ),
    StaffTask.Status.IN_PROGRESS: frozenset(
        {
            StaffTask.Status.COMPLETED,
            StaffTask.Status.CANCELLED,
        }
    ),
    StaffTask.Status.COMPLETED: frozenset(),
    StaffTask.Status.CANCELLED: frozenset(),
}

STAFF_ALLOWED_TARGET_STATUSES: frozenset[str] = frozenset(
    {
        StaffTask.Status.IN_PROGRESS,
        StaffTask.Status.COMPLETED,
    }
)


def get_scoped_tasks_queryset(user: User) -> QuerySet[StaffTask]:
    """Return StaffTask queryset scoped to the user's role, store, and assignee."""
    base_qs = StaffTask.objects.select_related(
        "store",
        "lot_batch",
        "lot_batch__product",
        "assigned_to",
        "assigned_by",
    ).all()
    scoped_qs = filter_queryset_by_store(base_qs, user)
    if user.role == User.Role.STAFF:
        return scoped_qs.filter(assigned_to_id=user.id)
    return scoped_qs


def ensure_user_can_access_task(*, actor: User, task: StaffTask) -> None:
    """Verify store and assignee access for a StaffTask instance."""
    if not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied("Bu işlem için aktif bir kullanıcı oturumu gerekir.")
    if actor.role == User.Role.ADMIN:
        return
    if not actor.store_id or not actor.store or not actor.store.is_active:
        raise PermissionDenied("Aktif bir mağaza atamanız bulunmuyor.")
    if task.store_id != actor.store_id:
        raise PermissionDenied("Başka bir mağazanın görevine erişemezsiniz.")
    if actor.role == User.Role.STAFF and task.assigned_to_id != actor.id:
        raise PermissionDenied("Yalnızca size atanan görevlere erişebilirsiniz.")


def create_staff_task(
    *,
    actor: User,
    lot_batch: LotBatch,
    task_type: str,
    assigned_to: User,
    store: Store | None = None,
    note: str = "",
    due_at=None,
) -> StaffTask:
    """Create and assign a StaffTask within the target store with audit logging."""
    if actor.role not in (User.Role.ADMIN, User.Role.MANAGER):
        raise PermissionDenied(
            "Görev atama yetkisi yalnızca yönetici veya admin kullanıcılarındadır."
        )

    target_store = resolve_target_store(actor, store)

    if lot_batch.store_id != target_store.id:
        raise ValidationError(
            {"lot_batch": "Seçilen LOT/parti hedef mağazaya ait olmalıdır."}
        )

    if not assigned_to.is_active:
        raise ValidationError(
            {"assigned_to": "Pasif bir kullanıcıya görev atanamaz."}
        )

    if assigned_to.role != User.Role.ADMIN and assigned_to.store_id != target_store.id:
        raise ValidationError(
            {"assigned_to": "Görev atanan personel hedef mağazada görevli olmalıdır."}
        )

    cleaned_note = normalize_text(note) if note else ""

    with transaction.atomic():
        task = StaffTask.objects.create(
            store=target_store,
            lot_batch=lot_batch,
            task_type=task_type,
            status=StaffTask.Status.PENDING,
            assigned_to=assigned_to,
            assigned_by=actor,
            note=cleaned_note,
            due_at=due_at,
        )
        record_audit_log(
            action="TASK_CREATED",
            entity_type="StaffTask",
            entity_id=task.id,
            store=target_store,
            actor=actor,
            metadata={
                "task_type": task.task_type,
                "status": task.status,
                "lot_batch_id": lot_batch.id,
                "assigned_to_id": assigned_to.id,
                "due_at": due_at.isoformat() if due_at else None,
            },
        )
    dispatch_notification(
        recipient=assigned_to,
        store=target_store,
        category=Notification.Category.TASK_ASSIGNED,
        title=f"Yeni Görev: {task.get_task_type_display()}",
        body=f"{lot_batch.product.name} (LOT {lot_batch.lot_number}) için görev atandı.",
        idempotency_key=f"task_assigned:{task.id}",
        payload={
            "task_id": task.id,
            "lot_batch_id": lot_batch.id,
            "task_type": task.task_type,
        },
    )
    return task


def transition_staff_task_status(
    *,
    actor: User,
    task_id: int,
    new_status: str,
    note: str | None = None,
) -> StaffTask:
    """Atomically transition a StaffTask status with role, scope, and audit checks."""
    with transaction.atomic():
        task = (
            StaffTask.objects.select_for_update()
            .select_related(
                "store",
                "lot_batch",
                "lot_batch__product",
                "assigned_to",
                "assigned_by",
            )
            .filter(pk=task_id)
            .first()
        )
        if task is None:
            raise NotFound("Görev bulunamadı.")

        ensure_user_can_access_task(actor=actor, task=task)

        if actor.role == User.Role.STAFF and new_status not in STAFF_ALLOWED_TARGET_STATUSES:
            raise PermissionDenied("Personel yalnızca görevi başlatabilir veya tamamlayabilir.")

        previous_status = task.status
        allowed_targets = ALLOWED_TASK_TRANSITIONS.get(previous_status, frozenset())
        if new_status not in allowed_targets:
            raise ValidationError(
                {
                    "status": (
                        f"'{previous_status}' durumundaki görev "
                        f"'{new_status}' durumuna geçirilemez."
                    )
                }
            )

        task.status = new_status
        if new_status == StaffTask.Status.COMPLETED:
            task.completed_at = timezone.now()
        if note is not None and note.strip():
            cleaned_note = normalize_text(note)
            task.note = f"{task.note}\n{cleaned_note}".strip() if task.note else cleaned_note

        task.save(update_fields=["status", "completed_at", "note", "updated_at"])

        record_audit_log(
            action="TASK_STATUS_CHANGED",
            entity_type="StaffTask",
            entity_id=task.id,
            store=task.store,
            actor=actor,
            metadata={
                "from_status": previous_status,
                "to_status": new_status,
                "task_type": task.task_type,
                "lot_batch_id": task.lot_batch_id,
                "assigned_to_id": task.assigned_to_id,
            },
        )
    return task
