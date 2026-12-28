"""Serializers for RafTakip operational staff tasks."""

from __future__ import annotations

from rest_framework import serializers

from apps.accounts.models import User
from apps.inventory.models import LotBatch
from apps.stores.models import Store
from apps.tasks.models import StaffTask
from apps.tasks.services import create_staff_task, transition_staff_task_status


class StaffTaskSerializer(serializers.ModelSerializer):
    """Read serializer for StaffTask instances."""

    store_code = serializers.CharField(source="store.code", read_only=True)
    lot_number = serializers.CharField(source="lot_batch.lot_number", read_only=True)
    product_id = serializers.IntegerField(source="lot_batch.product_id", read_only=True)
    product_name = serializers.CharField(source="lot_batch.product.name", read_only=True)
    product_barcode = serializers.CharField(source="lot_batch.product.barcode", read_only=True)
    assigned_to_username = serializers.CharField(source="assigned_to.username", read_only=True)
    assigned_by_username = serializers.CharField(source="assigned_by.username", read_only=True)

    class Meta:
        model = StaffTask
        fields = [
            "id",
            "store",
            "store_code",
            "lot_batch",
            "lot_number",
            "product_id",
            "product_name",
            "product_barcode",
            "task_type",
            "status",
            "assigned_to",
            "assigned_to_username",
            "assigned_by",
            "assigned_by_username",
            "note",
            "due_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class StaffTaskCreateSerializer(serializers.Serializer):
    """Input serializer for creating and assigning a StaffTask."""

    store = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.all(),
        required=False,
        allow_null=True,
    )
    lot_batch = serializers.PrimaryKeyRelatedField(
        queryset=LotBatch.objects.select_related("store")
    )
    task_type = serializers.ChoiceField(choices=StaffTask.TaskType.choices)
    assigned_to = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    note = serializers.CharField(required=False, allow_blank=True, default="", max_length=1000)
    due_at = serializers.DateTimeField(required=False, allow_null=True, default=None)

    def create(self, validated_data: dict) -> StaffTask:
        request = self.context["request"]
        return create_staff_task(
            actor=request.user,
            store=validated_data.get("store"),
            lot_batch=validated_data["lot_batch"],
            task_type=validated_data["task_type"],
            assigned_to=validated_data["assigned_to"],
            note=validated_data.get("note", ""),
            due_at=validated_data.get("due_at"),
        )


class StaffTaskStatusSerializer(serializers.Serializer):
    """Input serializer for transitioning a StaffTask status."""

    status = serializers.ChoiceField(choices=StaffTask.Status.choices)
    note = serializers.CharField(required=False, allow_blank=True, allow_null=True, max_length=1000)

    def save(self, **kwargs) -> StaffTask:
        request = self.context["request"]
        task_id = self.context["task_id"]
        return transition_staff_task_status(
            actor=request.user,
            task_id=task_id,
            new_status=self.validated_data["status"],
            note=self.validated_data.get("note"),
        )
