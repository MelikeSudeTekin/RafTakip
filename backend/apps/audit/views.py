"""Read-only API views for querying immutable audit trail records."""

from __future__ import annotations

from django.db.models import Q
from django.utils.dateparse import parse_date
from rest_framework import generics
from rest_framework.exceptions import ValidationError

from apps.accounts.models import User
from apps.accounts.permissions import HasStoreAccess, IsManagerOrAdmin, filter_queryset_by_store
from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.core.pagination import StandardResultsSetPagination


class AuditLogListView(generics.ListAPIView):
    """List store-scoped audit logs with filtering and pagination."""

    serializer_class = AuditLogSerializer
    permission_classes = [IsManagerOrAdmin, HasStoreAccess]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = filter_queryset_by_store(
            AuditLog.objects.select_related("store", "actor").all(),
            self.request.user,
        )
        params = self.request.query_params

        if self.request.user.role == User.Role.ADMIN:
            store_param = params.get("store_id") or params.get("store")
            if store_param:
                queryset = queryset.filter(store_id=store_param)

        action = (params.get("action") or "").strip()
        if action:
            queryset = queryset.filter(action__iexact=action)

        entity_type = (params.get("entity_type") or "").strip()
        if entity_type:
            queryset = queryset.filter(entity_type__iexact=entity_type)

        entity_id = (params.get("entity_id") or "").strip()
        if entity_id:
            queryset = queryset.filter(entity_id=entity_id)

        actor_param = (params.get("actor") or params.get("actor_id") or "").strip()
        if actor_param:
            queryset = queryset.filter(actor_id=actor_param)

        date_from_raw = (params.get("date_from") or "").strip()
        if date_from_raw:
            date_from = parse_date(date_from_raw)
            if date_from is None:
                raise ValidationError(
                    {"date_from": "Geçersiz tarih formatı. YYYY-MM-DD kullanın."}
                )
            queryset = queryset.filter(created_at__date__gte=date_from)

        date_to_raw = (params.get("date_to") or "").strip()
        if date_to_raw:
            date_to = parse_date(date_to_raw)
            if date_to is None:
                raise ValidationError(
                    {"date_to": "Geçersiz tarih formatı. YYYY-MM-DD kullanın."}
                )
            queryset = queryset.filter(created_at__date__lte=date_to)

        search = (params.get("search") or "").strip()
        if search:
            queryset = queryset.filter(
                Q(action__icontains=search)
                | Q(entity_type__icontains=search)
                | Q(entity_id__icontains=search)
                | Q(actor__username__icontains=search)
            )

        return queryset


class AuditLogDetailView(generics.RetrieveAPIView):
    """Retrieve a single store-scoped audit log entry."""

    serializer_class = AuditLogSerializer
    permission_classes = [IsManagerOrAdmin, HasStoreAccess]
    queryset = AuditLog.objects.select_related("store", "actor").all()
