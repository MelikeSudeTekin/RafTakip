"""API URL routing for RafTakip operational staff tasks."""

from django.urls import path

from apps.tasks.views import (
    StaffTaskDetailView,
    StaffTaskListCreateView,
    StaffTaskStatusUpdateView,
)

urlpatterns = [
    path("", StaffTaskListCreateView.as_view(), name="staff-task-list-create"),
    path("<int:pk>/", StaffTaskDetailView.as_view(), name="staff-task-detail"),
    path("<int:pk>/status/", StaffTaskStatusUpdateView.as_view(), name="staff-task-status"),
]
