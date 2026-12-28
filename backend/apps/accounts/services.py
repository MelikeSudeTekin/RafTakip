"""Business logic services for authentication and user management."""

from __future__ import annotations

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import User
from apps.audit.services import record_audit_log
from apps.stores.models import Store


def validate_role_store_assignment(role: str, store: Store | None) -> None:
    """Ensure non-ADMIN users are assigned to an active store."""
    if role != User.Role.ADMIN:
        if store is None:
            raise ValidationError(
                {"store": "MANAGER ve STAFF kullanıcıları için mağaza zorunludur."}
            )
        if not store.is_active:
            raise ValidationError({"store": "Pasif bir mağazaya kullanıcı atanamaz."})


def blacklist_refresh_token(raw_refresh_token: str) -> None:
    """Blacklist a refresh token so it can no longer be used."""
    try:
        token = RefreshToken(raw_refresh_token)
        token.blacklist()
    except TokenError as exc:
        raise ValidationError({"refresh": "Geçersiz veya süresi dolmuş refresh token."}) from exc


@transaction.atomic
def create_user_account(
    *,
    username: str,
    password: str,
    role: str = User.Role.STAFF,
    store: Store | None = None,
    email: str = "",
    first_name: str = "",
    last_name: str = "",
    is_active: bool = True,
    actor: User | None = None,
) -> User:
    """Create a user with validated password, role, and store scope."""
    validate_role_store_assignment(role, store)

    candidate = User(
        username=username,
        email=email,
        first_name=first_name,
        last_name=last_name,
        role=role,
        store=store,
        is_active=is_active,
    )
    try:
        validate_password(password, user=candidate)
    except DjangoValidationError as exc:
        raise ValidationError({"password": list(exc.messages)}) from exc

    user = User.objects.create_user(
        username=username,
        password=password,
        email=email,
        first_name=first_name,
        last_name=last_name,
        role=role,
        store=store,
        is_active=is_active,
    )
    record_audit_log(
        store=user.store,
        actor=actor,
        action="USER_CREATED",
        entity_type="User",
        entity_id=user.pk,
        metadata={
            "username": user.username,
            "role": user.role,
            "store_id": user.store_id,
            "is_active": user.is_active,
        },
    )
    return user


@transaction.atomic
def update_user_account(
    user: User,
    *,
    role: str | None = None,
    store: Store | None = None,
    store_provided: bool = False,
    email: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
    is_active: bool | None = None,
    password: str | None = None,
    actor: User | None = None,
) -> User:
    """Update user attributes while enforcing role/store invariants."""
    next_role = role if role is not None else user.role
    next_store = store if store_provided else user.store
    validate_role_store_assignment(next_role, next_store)

    changed_fields: list[str] = []
    if role is not None and role != user.role:
        changed_fields.append("role")
        user.role = role
    if store_provided and store != user.store:
        changed_fields.append("store_id")
        user.store = store
    if email is not None and email != user.email:
        changed_fields.append("email")
        user.email = email
    if first_name is not None and first_name != user.first_name:
        changed_fields.append("first_name")
        user.first_name = first_name
    if last_name is not None and last_name != user.last_name:
        changed_fields.append("last_name")
        user.last_name = last_name
    if is_active is not None and is_active != user.is_active:
        changed_fields.append("is_active")
        user.is_active = is_active

    if password is not None:
        try:
            validate_password(password, user=user)
        except DjangoValidationError as exc:
            raise ValidationError({"password": list(exc.messages)}) from exc
        user.set_password(password)
        changed_fields.append("password_changed")

    user.save()
    record_audit_log(
        store=user.store,
        actor=actor,
        action="USER_UPDATED",
        entity_type="User",
        entity_id=user.pk,
        metadata={
            "username": user.username,
            "role": user.role,
            "store_id": user.store_id,
            "is_active": user.is_active,
            "changed_fields": changed_fields,
        },
    )
    return user
