"""Serializers for authentication, profile, and user management."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import User
from apps.accounts.permissions import user_has_active_store
from apps.accounts.services import create_user_account, update_user_account
from apps.stores.models import Store


class StoreSummarySerializer(serializers.ModelSerializer):
    """Minimal store representation embedded in user profile responses."""

    class Meta:
        model = Store
        fields = [
            "id",
            "code",
            "name",
            "timezone",
            "warning_days",
            "critical_days",
            "is_active",
        ]
        read_only_fields = fields


class UserProfileSerializer(serializers.ModelSerializer):
    """Read-only user profile with role and store details."""

    store = StoreSummarySerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "store",
            "is_active",
            "last_login",
        ]
        read_only_fields = fields


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """JWT login serializer embedding role and store_id claims and checking store scope."""

    @classmethod
    def get_token(cls, user: User):
        token = super().get_token(user)
        token["role"] = user.role
        token["store_id"] = user.store_id
        return token

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        data = super().validate(attrs)
        if not user_has_active_store(self.user):
            raise AuthenticationFailed(
                "Kullanıcının aktif bir mağaza ataması bulunmuyor.",
                code="inactive_or_missing_store",
            )
        data["user"] = UserProfileSerializer(self.user).data
        return data


class LogoutSerializer(serializers.Serializer):
    """Serializer for refresh token invalidation on logout."""

    refresh = serializers.CharField(write_only=True, required=True)


class UserManageSerializer(serializers.ModelSerializer):
    """Serializer for ADMIN user creation and updates."""

    password = serializers.CharField(write_only=True, required=False, min_length=8)
    store = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "password",
            "email",
            "first_name",
            "last_name",
            "role",
            "store",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError(
                {"password": "Yeni kullanıcı için parola zorunludur."}
            )
        return attrs

    def create(self, validated_data: dict[str, Any]) -> User:
        request = self.context.get("request")
        actor = request.user if request is not None else None
        return create_user_account(
            username=validated_data["username"],
            password=validated_data["password"],
            role=validated_data.get("role", User.Role.STAFF),
            store=validated_data.get("store"),
            email=validated_data.get("email", ""),
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            is_active=validated_data.get("is_active", True),
            actor=actor,
        )

    def update(self, instance: User, validated_data: dict[str, Any]) -> User:
        request = self.context.get("request")
        actor = request.user if request is not None else None
        store_provided = "store" in validated_data
        return update_user_account(
            instance,
            role=validated_data.get("role"),
            store=validated_data.get("store"),
            store_provided=store_provided,
            email=validated_data.get("email"),
            first_name=validated_data.get("first_name"),
            last_name=validated_data.get("last_name"),
            is_active=validated_data.get("is_active"),
            password=validated_data.get("password"),
            actor=actor,
        )
