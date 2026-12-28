"""API views for RafTakip operational staff tasks."""

from __future__ import annotations

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import HasStoreAccess, IsManagerOrAdmin, IsStaffOrAbove
from apps.core.pagination import StandardResultsSetPagination
from apps.tasks.models import StaffTask
from apps.tasks.serializers import (
    StaffTaskCreateSerializer,
    StaffTaskSerializer,
    StaffTaskStatusSerializer,
)
from apps.tasks.services import get_scoped_tasks_queryset


class CanAccessStaffTask(BasePermission):
    """Restrict STAFF users to tasks assigned to them."""

    message = "Yalnızca size atanan görevlere erişebilirsiniz."

    def has_object_permission(self, request: Request, view: APIView, obj: StaffTask) -> bool:
        user = request.user
        if user.role == User.Role.STAFF:
            return obj.assigned_to_id == user.id
        return True


class StaffTaskListCreateView(generics.ListCreateAPIView):
    """List store/assignee-scoped tasks or assign a new task."""

    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsManagerOrAdmin(), HasStoreAccess()]
        return [IsStaffOrAbove(), HasStoreAccess()]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return StaffTaskCreateSerializer
        return StaffTaskSerializer

    def get_queryset(self):
        queryset = get_scoped_tasks_queryset(self.request.user)
        params = self.request.query_params

        if self.request.user.role == User.Role.ADMIN:
            store_param = params.get("store_id") or params.get("store")
            if store_param:
                queryset = queryset.filter(store_id=store_param)

        task_status = (params.get("status") or "").strip().upper()
        if task_status:
            queryset = queryset.filter(status=task_status)

        task_type = (params.get("task_type") or "").strip().upper()
        if task_type:
            queryset = queryset.filter(task_type=task_type)

        assigned_to = params.get("assigned_to")
        if assigned_to and self.request.user.role in (User.Role.ADMIN, User.Role.MANAGER):
            queryset = queryset.filter(assigned_to_id=assigned_to)

        lot_batch = params.get("lot_batch")
        if lot_batch:
            queryset = queryset.filter(lot_batch_id=lot_batch)

        overdue = (params.get("overdue") or "").strip().lower()
        if overdue == "true":
            queryset = queryset.filter(
                due_at__lt=timezone.now(),
                status__in=[StaffTask.Status.PENDING, StaffTask.Status.IN_PROGRESS],
            )

        return queryset

    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        task = serializer.save()
        return Response(StaffTaskSerializer(task).data, status=status.HTTP_201_CREATED)


class StaffTaskDetailView(generics.RetrieveAPIView):
    """Retrieve a single StaffTask within the user's store and assignee scope."""

    serializer_class = StaffTaskSerializer
    permission_classes = [IsStaffOrAbove, HasStoreAccess, CanAccessStaffTask]
    queryset = StaffTask.objects.select_related(
        "store",
        "lot_batch",
        "lot_batch__product",
        "assigned_to",
        "assigned_by",
    ).all()


class StaffTaskStatusUpdateView(APIView):
    """Transition a StaffTask status with role, store, and audit enforcement."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(request=StaffTaskStatusSerializer, responses={200: StaffTaskSerializer})
    def post(self, request: Request, pk: int) -> Response:
        serializer = StaffTaskStatusSerializer(
            data=request.data,
            context={"request": request, "task_id": pk},
        )
        serializer.is_valid(raise_exception=True)
        task = serializer.save()
        return Response(StaffTaskSerializer(task).data, status=status.HTTP_200_OK)
