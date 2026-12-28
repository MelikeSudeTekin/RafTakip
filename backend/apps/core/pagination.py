"""Shared pagination classes for RafTakip API endpoints."""

from __future__ import annotations

from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    """Default pagination: 20 items per page, capped at 100."""

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
