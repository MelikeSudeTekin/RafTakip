"""API views for RafTakip lot intake and stock movement history."""

from __future__ import annotations

import re

from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, serializers, status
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
from apps.catalog.services import resolve_target_store
from apps.core.pagination import StandardResultsSetPagination
from apps.inventory.expiry_service import (
    acknowledge_expiry_alert,
    scan_all_stores_expiry_alerts,
    scan_store_expiry_alerts,
)
from apps.inventory.models import ExpiryAlert, LotBatch, StockMovement
from apps.inventory.serializers import (
    ExpiryAlertSerializer,
    ExpiryScanRequestSerializer,
    FefoStockOutSerializer,
    LotAdjustmentSerializer,
    LotBatchSerializer,
    LotIntakeSerializer,
    StockMovementSerializer,
)


def _apply_admin_store_filter(queryset, request: Request):
    """Allow ADMIN users to filter list endpoints by store_id or store."""
    if request.user.role != User.Role.ADMIN:
        return queryset
    params = request.query_params
    store_param = params.get("store_id") or params.get("store")
    if store_param:
        return queryset.filter(store_id=store_param)
    return queryset


class LotBatchListView(generics.ListAPIView):
    """List store-scoped lot batches ordered by FEFO."""

    serializer_class = LotBatchSerializer
    permission_classes = [IsStaffOrAbove, HasStoreAccess]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = filter_queryset_by_store(
            LotBatch.objects.select_related("store", "product").all(),
            self.request.user,
        )
        queryset = _apply_admin_store_filter(queryset, self.request)

        params = self.request.query_params
        product_id = params.get("product")
        if product_id:
            queryset = queryset.filter(product_id=product_id)

        barcode = (params.get("barcode") or "").strip()
        if barcode:
            normalized_barcode = re.sub(r"[\s-]+", "", barcode).upper()
            queryset = queryset.filter(product__barcode=normalized_barcode)

        lot_status = (params.get("status") or "").strip().upper()
        if lot_status:
            queryset = queryset.filter(status=lot_status)

        lot_number = (params.get("lot_number") or "").strip()
        if lot_number:
            queryset = queryset.filter(lot_number__icontains=lot_number)

        search = (params.get("search") or "").strip()
        if search:
            normalized_search_barcode = re.sub(r"[\s-]+", "", search).upper()
            query = (
                Q(lot_number__icontains=search)
                | Q(product__name__icontains=search)
                | Q(product__barcode__icontains=search)
            )
            if normalized_search_barcode:
                query |= Q(product__barcode__icontains=normalized_search_barcode)
            queryset = queryset.filter(query)

        return queryset


class LotBatchDetailView(generics.RetrieveAPIView):
    """Retrieve a single store-scoped lot batch."""

    serializer_class = LotBatchSerializer
    permission_classes = [IsStaffOrAbove, HasStoreAccess]
    queryset = LotBatch.objects.select_related("store", "product").all()


class LotIntakeView(APIView):
    """Accept a new product lot/batch and record its INTAKE stock movement."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(
        request=LotIntakeSerializer,
        responses={
            201: inline_serializer(
                name="LotIntakeResponse",
                fields={
                    "lot": LotBatchSerializer(),
                    "movement": StockMovementSerializer(),
                },
            )
        },
    )
    def post(self, request: Request) -> Response:
        serializer = LotIntakeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        lot_batch, movement = serializer.save()
        return Response(
            {
                "lot": LotBatchSerializer(lot_batch).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_201_CREATED,
        )


class FefoStockOutView(APIView):
    """Deduct stock atomically in deterministic FEFO order."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(
        request=FefoStockOutSerializer,
        responses={
            200: inline_serializer(
                name="FefoStockOutResponse",
                fields={
                    "product": serializers.IntegerField(allow_null=True),
                    "total_deducted": serializers.IntegerField(),
                    "lots": LotBatchSerializer(many=True),
                    "movements": StockMovementSerializer(many=True),
                },
            )
        },
    )
    def post(self, request: Request) -> Response:
        serializer = FefoStockOutSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        updated_lots, movements = serializer.save()
        product_id = updated_lots[0].product_id if updated_lots else None
        total_deducted = sum(movement.quantity for movement in movements)
        return Response(
            {
                "product": product_id,
                "total_deducted": total_deducted,
                "lots": LotBatchSerializer(updated_lots, many=True).data,
                "movements": StockMovementSerializer(movements, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class LotStockAdjustView(APIView):
    """Authorized stock adjustment or waste movement on a specific lot batch."""

    permission_classes = [IsManagerOrAdmin, HasStoreAccess]

    @extend_schema(
        request=LotAdjustmentSerializer,
        responses={
            200: inline_serializer(
                name="LotAdjustResponse",
                fields={
                    "lot": LotBatchSerializer(),
                    "movement": StockMovementSerializer(),
                },
            )
        },
    )
    def post(self, request: Request, pk: int) -> Response:
        lot_batch = get_object_or_404(
            LotBatch.objects.select_related("store", "product"),
            pk=pk,
        )
        self.check_object_permissions(request, lot_batch)
        serializer = LotAdjustmentSerializer(
            data=request.data,
            context={"request": request, "lot_batch": lot_batch},
        )
        serializer.is_valid(raise_exception=True)
        updated_lot, movement = serializer.save()
        return Response(
            {
                "lot": LotBatchSerializer(updated_lot).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_200_OK,
        )


class StockMovementListView(generics.ListAPIView):
    """List store-scoped immutable stock movement ledger records."""

    serializer_class = StockMovementSerializer
    permission_classes = [IsStaffOrAbove, HasStoreAccess]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = filter_queryset_by_store(
            StockMovement.objects.select_related("store", "lot_batch", "lot_batch__product").all(),
            self.request.user,
        )
        queryset = _apply_admin_store_filter(queryset, self.request)

        params = self.request.query_params
        lot_batch_id = params.get("lot_batch")
        if lot_batch_id:
            queryset = queryset.filter(lot_batch_id=lot_batch_id)

        product_id = params.get("product")
        if product_id:
            queryset = queryset.filter(lot_batch__product_id=product_id)

        movement_type = (params.get("movement_type") or "").strip().upper()
        if movement_type:
            queryset = queryset.filter(movement_type=movement_type)

        return queryset


class ExpiryAlertListView(generics.ListAPIView):
    """List store-scoped SKT expiry alerts."""

    serializer_class = ExpiryAlertSerializer
    permission_classes = [IsStaffOrAbove, HasStoreAccess]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = filter_queryset_by_store(
            ExpiryAlert.objects.select_related(
                "store",
                "lot_batch",
                "lot_batch__product",
            ).all(),
            self.request.user,
        )
        queryset = _apply_admin_store_filter(queryset, self.request)

        params = self.request.query_params
        alert_level = (params.get("alert_level") or "").strip().upper()
        if alert_level:
            queryset = queryset.filter(alert_level=alert_level)

        alert_date = (params.get("alert_date") or "").strip()
        if alert_date:
            queryset = queryset.filter(alert_date=alert_date)

        lot_batch_id = params.get("lot_batch")
        if lot_batch_id:
            queryset = queryset.filter(lot_batch_id=lot_batch_id)

        product_id = params.get("product")
        if product_id:
            queryset = queryset.filter(lot_batch__product_id=product_id)

        is_acknowledged = params.get("is_acknowledged")
        if is_acknowledged is not None:
            lowered = is_acknowledged.strip().lower()
            if lowered in {"true", "1", "yes"}:
                queryset = queryset.filter(is_acknowledged=True)
            elif lowered in {"false", "0", "no"}:
                queryset = queryset.filter(is_acknowledged=False)

        return queryset


class ExpiryAlertAcknowledgeView(APIView):
    """Acknowledge a store-scoped SKT expiry alert."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(request=None, responses={200: ExpiryAlertSerializer})
    def post(self, request: Request, pk: int) -> Response:
        alert = acknowledge_expiry_alert(alert_id=pk, actor=request.user)
        return Response(ExpiryAlertSerializer(alert).data, status=status.HTTP_200_OK)


class ExpiryAlertScanView(APIView):
    """Trigger an idempotent SKT expiry scan for a store or all active stores (ADMIN)."""

    permission_classes = [IsManagerOrAdmin, HasStoreAccess]

    @extend_schema(
        request=ExpiryScanRequestSerializer,
        responses={
            200: inline_serializer(
                name="ExpiryScanResponse",
                fields={"results": serializers.ListField(child=serializers.DictField())},
            )
        },
    )
    def post(self, request: Request) -> Response:
        serializer = ExpiryScanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        requested_store = serializer.validated_data.get("store")

        if request.user.role == User.Role.ADMIN and requested_store is None:
            results = scan_all_stores_expiry_alerts(actor=request.user)
        else:
            target_store = resolve_target_store(actor=request.user, store=requested_store)
            results = [scan_store_expiry_alerts(target_store, actor=request.user)]

        payload = [
            {
                "store": r.store_id,
                "alert_date": r.alert_date.isoformat(),
                "scanned_lots": r.scanned_lots,
                "status_updated_lots": r.status_updated_lots,
                "alerts_created": r.alerts_created,
                "alerts_skipped": r.alerts_skipped,
            }
            for r in results
        ]
        return Response({"results": payload}, status=status.HTTP_200_OK)
