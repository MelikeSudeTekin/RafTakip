"""API views for RafTakip product catalog."""

from __future__ import annotations

import re

from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import (
    HasStoreAccess,
    IsManagerOrAdmin,
    IsStaffOrAbove,
    filter_queryset_by_store,
)
from apps.catalog.models import Category, Product
from apps.catalog.serializers import CategorySerializer, ProductSerializer
from apps.catalog.services import (
    deactivate_category,
    deactivate_product,
    lookup_product_by_barcode,
)
from apps.core.pagination import StandardResultsSetPagination


def _parse_bool_param(raw_value: str | None) -> bool | None:
    """Parse an optional boolean query parameter."""
    if raw_value is None or raw_value == "":
        return None
    normalized = raw_value.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValidationError({"is_active": "Geçersiz boolean filtre değeri."})


def _apply_admin_store_filter(queryset, request: Request):
    """Allow ADMIN users to filter list endpoints by store_id or store."""
    if request.user.role != User.Role.ADMIN:
        return queryset
    params = request.query_params
    store_param = params.get("store_id") or params.get("store")
    if store_param:
        return queryset.filter(store_id=store_param)
    return queryset


class CategoryListCreateView(generics.ListCreateAPIView):
    """List or create store-scoped categories."""

    serializer_class = CategorySerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsStaffOrAbove(), HasStoreAccess()]
        return [IsManagerOrAdmin(), HasStoreAccess()]

    def get_queryset(self):
        queryset = filter_queryset_by_store(
            Category.objects.select_related("store").all(),
            self.request.user,
        )
        queryset = _apply_admin_store_filter(queryset, self.request)

        is_active = _parse_bool_param(self.request.query_params.get("is_active"))
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active)

        search = (self.request.query_params.get("search") or "").strip()
        if search:
            queryset = queryset.filter(name__icontains=search)

        return queryset


class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or soft-deactivate a category."""

    serializer_class = CategorySerializer
    queryset = Category.objects.select_related("store").all()
    http_method_names = ["get", "patch", "put", "delete", "head", "options"]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsStaffOrAbove(), HasStoreAccess()]
        return [IsManagerOrAdmin(), HasStoreAccess()]

    def perform_destroy(self, instance: Category) -> None:
        deactivate_category(instance, actor=self.request.user)


class ProductListCreateView(generics.ListCreateAPIView):
    """List, search, or create store-scoped products."""

    serializer_class = ProductSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsStaffOrAbove(), HasStoreAccess()]
        return [IsManagerOrAdmin(), HasStoreAccess()]

    def get_queryset(self):
        queryset = filter_queryset_by_store(
            Product.objects.select_related("store", "category").all(),
            self.request.user,
        )
        queryset = _apply_admin_store_filter(queryset, self.request)

        category_param = self.request.query_params.get("category")
        if category_param:
            queryset = queryset.filter(category_id=category_param)

        is_active = _parse_bool_param(self.request.query_params.get("is_active"))
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active)

        search = (self.request.query_params.get("search") or "").strip()
        if search:
            normalized_barcode_term = re.sub(r"[\s-]+", "", search).upper()
            query = Q(name__icontains=search) | Q(sku__icontains=search) | Q(
                barcode__icontains=search
            )
            if normalized_barcode_term:
                query |= Q(barcode__icontains=normalized_barcode_term)
            queryset = queryset.filter(query)

        return queryset


class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or soft-deactivate a product."""

    serializer_class = ProductSerializer
    queryset = Product.objects.select_related("store", "category").all()
    http_method_names = ["get", "patch", "put", "delete", "head", "options"]

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsStaffOrAbove(), HasStoreAccess()]
        return [IsManagerOrAdmin(), HasStoreAccess()]

    def perform_destroy(self, instance: Product) -> None:
        deactivate_product(instance, actor=self.request.user)


class ProductBarcodeLookupView(APIView):
    """Lookup an active product by normalized barcode within the accessible store."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]
    throttle_scope = "barcode_lookup"

    @extend_schema(
        parameters=[
            OpenApiParameter(name="barcode", type=str, required=True),
            OpenApiParameter(name="store_id", type=int, required=False),
            OpenApiParameter(name="include_inactive", type=bool, required=False),
        ],
        responses={200: ProductSerializer},
    )
    def get(self, request: Request) -> Response:
        raw_barcode = request.query_params.get("barcode")
        if not raw_barcode:
            raise ValidationError({"barcode": "barcode sorgu parametresi zorunludur."})

        store_param = request.query_params.get("store_id")
        store_id: int | None = None
        if store_param:
            try:
                store_id = int(store_param)
            except ValueError as exc:
                raise ValidationError({"store_id": "Geçersiz store_id değeri."}) from exc

        include_inactive = _parse_bool_param(request.query_params.get("include_inactive")) or False
        product = lookup_product_by_barcode(
            actor=request.user,
            raw_barcode=raw_barcode,
            store_id=store_id,
            include_inactive=include_inactive,
        )
        return Response(ProductSerializer(product).data)
