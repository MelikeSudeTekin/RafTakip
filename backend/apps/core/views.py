"""Core API views."""

import logging

from django.db import DatabaseError, connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class HealthCheckView(APIView):
    """Minimal liveness endpoint that exposes no internal system details."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        responses={
            200: inline_serializer(
                name="HealthCheckResponse",
                fields={"status": serializers.CharField()},
            )
        }
    )
    def get(self, request: Request) -> Response:
        """Return service liveness status."""
        return Response({"status": "ok"})


class ReadinessCheckView(APIView):
    """Readiness endpoint verifying database connectivity without leaking internals."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        responses={
            200: inline_serializer(
                name="ReadinessCheckResponse",
                fields={"status": serializers.CharField()},
            ),
            503: inline_serializer(
                name="ReadinessUnavailableResponse",
                fields={"status": serializers.CharField()},
            ),
        }
    )
    def get(self, request: Request) -> Response:
        """Return service readiness status."""
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except DatabaseError:
            logger.warning("Readiness check failed due to database error.")
            return Response(
                {"status": "unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"status": "ready"})
