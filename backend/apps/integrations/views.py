"""API views for OCR prototype drafts and POS sandbox contract endpoints."""

from __future__ import annotations

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import (
    HasStoreAccess,
    IsManagerOrAdmin,
    IsStaffOrAbove,
    filter_queryset_by_store,
)
from apps.core.pagination import StandardResultsSetPagination
from apps.integrations.models import OCRScanDraft, POSSyncRecord
from apps.integrations.serializers import (
    OCRScanDraftConfirmSerializer,
    OCRScanDraftCreateSerializer,
    OCRScanDraftRejectSerializer,
    OCRScanDraftSerializer,
    POSSandboxSaleSerializer,
    POSSyncRecordSerializer,
)
from apps.integrations.services import (
    confirm_ocr_draft,
    create_ocr_draft,
    process_pos_sandbox_sale,
    reject_ocr_draft,
)
from apps.stores.models import Store


class OCRScanDraftListCreateView(generics.ListCreateAPIView):
    """List OCR scan drafts or create a new prototype extraction draft."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        if self.request.method == "POST":
            return OCRScanDraftCreateSerializer
        return OCRScanDraftSerializer

    def get_queryset(self):
        queryset = OCRScanDraft.objects.select_related(
            "store", "created_by", "verified_by", "confirmed_lot_batch"
        ).order_by("-created_at", "-id")
        queryset = filter_queryset_by_store(queryset, self.request.user)
        status_filter = (self.request.query_params.get("status") or "").strip().upper()
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset

    @extend_schema(
        request=OCRScanDraftCreateSerializer,
        responses={201: OCRScanDraftSerializer},
    )
    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = OCRScanDraftCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        store = None
        if "store_id" in serializer.validated_data:
            store = get_object_or_404(Store, pk=serializer.validated_data["store_id"])
        draft = create_ocr_draft(
            actor=request.user,
            raw_text=serializer.validated_data["raw_text"],
            image_name=serializer.validated_data.get("image_name", ""),
            store=store,
        )
        return Response(OCRScanDraftSerializer(draft).data, status=status.HTTP_201_CREATED)


class OCRScanDraftConfirmView(APIView):
    """Confirm human-verified OCR fields and create a LotBatch via intake_lot."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(
        request=OCRScanDraftConfirmSerializer,
        responses={200: OCRScanDraftSerializer},
    )
    def post(self, request: Request, draft_id: int) -> Response:
        draft = get_object_or_404(OCRScanDraft, pk=draft_id)
        self.check_object_permissions(request, draft)
        serializer = OCRScanDraftConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        confirmed_draft, _, _ = confirm_ocr_draft(
            actor=request.user,
            draft=draft,
            product=serializer.validated_data.get("product"),
            barcode=serializer.validated_data.get("barcode"),
            lot_number=serializer.validated_data["lot_number"],
            expiration_date=serializer.validated_data["expiration_date"],
            quantity=serializer.validated_data["quantity"],
            reason=serializer.validated_data.get("reason", ""),
        )
        return Response(OCRScanDraftSerializer(confirmed_draft).data, status=status.HTTP_200_OK)


class OCRScanDraftRejectView(APIView):
    """Reject an OCR draft without modifying inventory."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(
        request=OCRScanDraftRejectSerializer,
        responses={200: OCRScanDraftSerializer},
    )
    def post(self, request: Request, draft_id: int) -> Response:
        draft = get_object_or_404(OCRScanDraft, pk=draft_id)
        self.check_object_permissions(request, draft)
        serializer = OCRScanDraftRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rejected_draft = reject_ocr_draft(
            actor=request.user,
            draft=draft,
            rejection_reason=serializer.validated_data.get("rejection_reason", ""),
        )
        return Response(OCRScanDraftSerializer(rejected_draft).data, status=status.HTTP_200_OK)


class POSSandboxSaleView(APIView):
    """Process a sandbox POS sale event idempotently against FEFO inventory."""

    permission_classes = [IsManagerOrAdmin, HasStoreAccess]

    @extend_schema(
        request=POSSandboxSaleSerializer,
        responses={200: POSSyncRecordSerializer, 201: POSSyncRecordSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = POSSandboxSaleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        store = None
        if "store_id" in serializer.validated_data:
            store = get_object_or_404(Store, pk=serializer.validated_data["store_id"])
        record, created = process_pos_sandbox_sale(
            actor=request.user,
            external_transaction_id=serializer.validated_data["external_transaction_id"],
            occurred_at=serializer.validated_data["occurred_at"],
            lines=serializer.validated_data["lines"],
            store=store,
        )
        http_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(POSSyncRecordSerializer(record).data, status=http_status)


class POSSyncRecordListView(generics.ListAPIView):
    """List POS sandbox sync records scoped to the user's store."""

    serializer_class = POSSyncRecordSerializer
    permission_classes = [IsManagerOrAdmin, HasStoreAccess]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = POSSyncRecord.objects.select_related("store", "triggered_by").order_by(
            "-created_at", "-id"
        )
        return filter_queryset_by_store(queryset, self.request.user)
