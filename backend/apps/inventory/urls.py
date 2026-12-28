"""API URL routing for RafTakip inventory lots and stock movements."""

from django.urls import path

from apps.inventory.views import (
    ExpiryAlertAcknowledgeView,
    ExpiryAlertListView,
    ExpiryAlertScanView,
    FefoStockOutView,
    LotBatchDetailView,
    LotBatchListView,
    LotIntakeView,
    LotStockAdjustView,
    StockMovementListView,
)

urlpatterns = [
    path("lots/", LotBatchListView.as_view(), name="lot-list"),
    path("lots/intake/", LotIntakeView.as_view(), name="lot-intake"),
    path("lots/<int:pk>/", LotBatchDetailView.as_view(), name="lot-detail"),
    path("lots/<int:pk>/adjust/", LotStockAdjustView.as_view(), name="lot-adjust"),
    path("fefo-out/", FefoStockOutView.as_view(), name="fefo-stock-out"),
    path("movements/", StockMovementListView.as_view(), name="stock-movement-list"),
    path("alerts/", ExpiryAlertListView.as_view(), name="expiry-alert-list"),
    path("alerts/scan/", ExpiryAlertScanView.as_view(), name="expiry-alert-scan"),
    path(
        "alerts/<int:pk>/acknowledge/",
        ExpiryAlertAcknowledgeView.as_view(),
        name="expiry-alert-acknowledge",
    ),
]
