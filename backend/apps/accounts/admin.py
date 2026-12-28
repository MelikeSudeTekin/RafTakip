"""Django admin configuration for custom User model."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin view for RafTakip User with role and store fields."""

    list_display = ("username", "email", "role", "store", "is_active", "is_staff")
    list_filter = ("role", "is_active", "store")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("RafTakip", {"fields": ("role", "store")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("RafTakip", {"fields": ("role", "store")}),
    )
