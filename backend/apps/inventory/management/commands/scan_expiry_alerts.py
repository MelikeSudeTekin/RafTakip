"""Management command to run idempotent daily SKT expiry alert scans."""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.inventory.expiry_service import (
    scan_all_stores_expiry_alerts,
    scan_store_expiry_alerts,
)
from apps.stores.models import Store


class Command(BaseCommand):
    """Run SKT expiry scan for a specific store or all active stores."""

    help = "Scan active lot batches for approaching/expired SKT and create idempotent alerts."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--store-code",
            type=str,
            default="",
            help="Optional store code to scan only a single active store.",
        )

    def handle(self, *args, **options) -> None:
        store_code = (options.get("store_code") or "").strip()
        if store_code:
            store = Store.objects.filter(code=store_code, is_active=True).first()
            if store is None:
                raise CommandError(f"Aktif mağaza bulunamadı: {store_code}")
            results = [scan_store_expiry_alerts(store)]
        else:
            results = scan_all_stores_expiry_alerts()

        total_created = sum(r.alerts_created for r in results)
        total_skipped = sum(r.alerts_skipped for r in results)
        self.stdout.write(
            self.style.SUCCESS(
                f"Scanned {len(results)} store(s): "
                f"created={total_created}, skipped={total_skipped}"
            )
        )
