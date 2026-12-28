"""Django admin registration for StaffTask."""

from django.contrib import admin

from apps.tasks.models import StaffTask


@admin.register(StaffTask)
class StaffTaskAdmin(admin.ModelAdmin):
    list_display = ("id", "store", "lot_batch", "task_type", "status", "assigned_to", "due_at")
    list_filter = ("status", "task_type", "store")
    search_fields = ("lot_batch__lot_number", "assigned_to__username", "note")
