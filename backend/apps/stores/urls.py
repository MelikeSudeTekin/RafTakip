"""URL routing for store endpoints."""

from django.urls import path

from apps.stores.views import StoreDetailView, StoreListView

urlpatterns = [
    path("stores/", StoreListView.as_view(), name="store-list"),
    path("stores/<int:pk>/", StoreDetailView.as_view(), name="store-detail"),
]
