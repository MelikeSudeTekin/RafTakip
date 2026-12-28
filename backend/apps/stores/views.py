"""Store views demonstrating role and store-scoped access."""

from __future__ import annotations

from rest_framework import generics

from apps.accounts.permissions import HasStoreAccess, IsStaffOrAbove, filter_queryset_by_store
from apps.accounts.serializers import StoreSummarySerializer
from apps.stores.models import Store


class StoreListView(generics.ListAPIView):
    """List stores visible to the current user (all for ADMIN, own store otherwise)."""

    permission_classes = [IsStaffOrAbove]
    serializer_class = StoreSummarySerializer

    def get_queryset(self):
        return filter_queryset_by_store(Store.objects.all(), self.request.user, store_field="id")


class StoreDetailView(generics.RetrieveAPIView):
    """Retrieve a store only if the user is ADMIN or assigned to that store."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]
    serializer_class = StoreSummarySerializer
    queryset = Store.objects.all()
