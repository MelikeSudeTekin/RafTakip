"""Tests for OpenAPI schema, docs UI endpoints, and demo seed command."""

from __future__ import annotations

from io import StringIO

import pytest
import yaml
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Product
from apps.inventory.models import LotBatch
from apps.stores.models import Store
from apps.tasks.models import StaffTask


@pytest.mark.django_db
def test_openapi_schema_and_docs_endpoints_are_accessible() -> None:
    """OpenAPI schema, Swagger UI, and ReDoc endpoints serve valid responses."""
    client = APIClient()

    schema_response = client.get("/api/v1/schema/")
    assert schema_response.status_code == 200
    parsed = yaml.safe_load(schema_response.content.decode("utf-8"))
    assert parsed["openapi"].startswith("3.")
    assert parsed["info"]["title"] == "RafTakip API"

    expected_paths = {
        "/api/v1/health/",
        "/api/v1/auth/login/",
        "/api/v1/auth/me/",
        "/api/v1/catalog/products/",
        "/api/v1/catalog/products/lookup/",
        "/api/v1/inventory/lots/intake/",
        "/api/v1/inventory/fefo-out/",
        "/api/v1/tasks/",
    }
    assert expected_paths.issubset(set(parsed["paths"].keys()))

    docs_response = client.get("/api/v1/docs/")
    assert docs_response.status_code == 200
    assert "SwaggerUIBundle" in docs_response.content.decode("utf-8")

    redoc_response = client.get("/api/v1/redoc/")
    assert redoc_response.status_code == 200
    assert "redoc" in redoc_response.content.decode("utf-8").lower()


@pytest.mark.django_db
def test_seed_demo_data_requires_debug_or_force_and_is_idempotent() -> None:
    """seed_demo_data blocks non-debug runs without --force and stays idempotent."""
    with override_settings(DEBUG=False):
        with pytest.raises(CommandError):
            call_command("seed_demo_data")

    out = StringIO()
    call_command("seed_demo_data", force=True, stdout=out)
    assert "DEMO-01" in out.getvalue()

    assert Store.objects.filter(code="DEMO-01").count() == 1
    assert User.objects.filter(username__startswith="demo_").count() == 3
    assert Product.objects.filter(store__code="DEMO-01").count() == 3
    assert LotBatch.objects.filter(store__code="DEMO-01").count() == 3
    assert StaffTask.objects.filter(store__code="DEMO-01").count() == 1

    # Running a second time must not duplicate any records.
    call_command("seed_demo_data", force=True, stdout=StringIO())
    assert Store.objects.filter(code="DEMO-01").count() == 1
    assert User.objects.filter(username__startswith="demo_").count() == 3
    assert Product.objects.filter(store__code="DEMO-01").count() == 3
    assert LotBatch.objects.filter(store__code="DEMO-01").count() == 3
    assert StaffTask.objects.filter(store__code="DEMO-01").count() == 1
