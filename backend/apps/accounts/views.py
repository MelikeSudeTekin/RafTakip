"""Authentication, profile, and user management views."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.models import User
from apps.accounts.permissions import IsAdmin, IsStaffOrAbove
from apps.accounts.serializers import (
    CustomTokenObtainPairSerializer,
    LogoutSerializer,
    UserManageSerializer,
    UserProfileSerializer,
)
from apps.accounts.services import blacklist_refresh_token


class LoginView(TokenObtainPairView):
    """Issue JWT access/refresh pair with role and store claims."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_login"
    serializer_class = CustomTokenObtainPairSerializer


class RefreshView(TokenRefreshView):
    """Rotate refresh token and issue a new access token."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_refresh"


class LogoutView(APIView):
    """Blacklist the provided refresh token to end the session."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=LogoutSerializer, responses={204: None})
    def post(self, request: Request) -> Response:
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        blacklist_refresh_token(serializer.validated_data["refresh"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Return the authenticated user's profile, role, and store."""

    permission_classes = [IsStaffOrAbove]

    @extend_schema(responses={200: UserProfileSerializer})
    def get(self, request: Request) -> Response:
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)


class UserListCreateView(generics.ListCreateAPIView):
    """ADMIN-only endpoint to list or create users."""

    permission_classes = [IsAdmin]
    queryset = User.objects.select_related("store").all()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return UserManageSerializer
        return UserProfileSerializer


class UserDetailView(generics.RetrieveUpdateAPIView):
    """ADMIN-only endpoint to retrieve or update a user."""

    permission_classes = [IsAdmin]
    queryset = User.objects.select_related("store").all()
    http_method_names = ["get", "patch", "put", "head", "options"]

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return UserManageSerializer
        return UserProfileSerializer
