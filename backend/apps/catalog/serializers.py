"""Serializers for RafTakip catalog categories and products."""

from __future__ import annotations

from rest_framework import serializers

from apps.catalog.models import Category, Product
from apps.catalog.services import (
    create_category,
    create_product,
    update_category,
    update_product,
)
from apps.stores.models import Store


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for reading and writing store-scoped categories."""

    store = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Category
        fields = ["id", "store", "name", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]
        validators = []

    def create(self, validated_data):
        actor = self.context["request"].user
        return create_category(
            actor=actor,
            name=validated_data["name"],
            store=validated_data.get("store"),
            is_active=validated_data.get("is_active", True),
        )

    def update(self, instance, validated_data):
        request = self.context.get("request")
        actor = request.user if request is not None else None
        return update_category(
            instance,
            name=validated_data.get("name"),
            is_active=validated_data.get("is_active"),
            actor=actor,
        )


class ProductSerializer(serializers.ModelSerializer):
    """Serializer for reading and writing store-scoped products."""

    store = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.all(),
        required=False,
        allow_null=True,
    )
    category_name = serializers.CharField(source="category.name", read_only=True)
    sku = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    unit = serializers.CharField(max_length=32, required=False, default="adet")

    class Meta:
        model = Product
        fields = [
            "id",
            "store",
            "category",
            "category_name",
            "barcode",
            "name",
            "sku",
            "unit",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "category_name", "created_at", "updated_at"]
        validators = []

    def create(self, validated_data):
        actor = self.context["request"].user
        return create_product(
            actor=actor,
            category=validated_data["category"],
            barcode=validated_data["barcode"],
            name=validated_data["name"],
            sku=validated_data.get("sku", ""),
            unit=validated_data.get("unit", "adet"),
            store=validated_data.get("store"),
            is_active=validated_data.get("is_active", True),
        )

    def update(self, instance, validated_data):
        request = self.context.get("request")
        actor = request.user if request is not None else None
        return update_product(
            instance,
            category=validated_data.get("category"),
            barcode=validated_data.get("barcode"),
            name=validated_data.get("name"),
            sku=validated_data.get("sku"),
            unit=validated_data.get("unit"),
            is_active=validated_data.get("is_active"),
            actor=actor,
        )
