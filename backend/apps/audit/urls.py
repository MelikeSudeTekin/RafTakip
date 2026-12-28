"""URL routing for audit trail API."""

from django.urls import path

from apps.audit.views import AuditLogDetailView, AuditLogListView

urlpatterns = [
    path("logs/", AuditLogListView.as_view(), name="audit-log-list"),
    path("logs/<int:pk>/", AuditLogDetailView.as_view(), name="audit-log-detail"),
]
