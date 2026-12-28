"""URL routing for RafTakip OCR prototype and POS sandbox APIs."""

from django.urls import path

from apps.integrations.views import (
    OCRScanDraftConfirmView,
    OCRScanDraftListCreateView,
    OCRScanDraftRejectView,
    POSSandboxSaleView,
    POSSyncRecordListView,
)

urlpatterns = [
    path("ocr/drafts/", OCRScanDraftListCreateView.as_view(), name="ocr-draft-list-create"),
    path(
        "ocr/drafts/<int:draft_id>/confirm/",
        OCRScanDraftConfirmView.as_view(),
        name="ocr-draft-confirm",
    ),
    path(
        "ocr/drafts/<int:draft_id>/reject/",
        OCRScanDraftRejectView.as_view(),
        name="ocr-draft-reject",
    ),
    path("pos/sandbox/sale/", POSSandboxSaleView.as_view(), name="pos-sandbox-sale"),
    path("pos/records/", POSSyncRecordListView.as_view(), name="pos-sync-record-list"),
]
