"""Idempotent management command to populate local demo/test data."""

from __future__ import annotations

import os
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.inventory.expiry_service import scan_store_expiry_alerts
from apps.inventory.models import LotBatch
from apps.inventory.services import intake_lot
from apps.stores.models import Store
from apps.tasks.models import StaffTask
from apps.tasks.services import create_staff_task


class Command(BaseCommand):
    """Populate deterministic, idempotent demo data for local development and testing."""

    help = "Create idempotent demo store, users, catalog, lots, expiry alerts, and tasks."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--force",
            action="store_true",
            help="Allow running even when DEBUG is False (for staging/test verification).",
        )

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        if not settings.DEBUG and not options["force"]:
            raise CommandError(
                "seed_demo_data requires DEBUG=True or explicit --force flag."
            )

        demo_password = os.environ.get("DEMO_USER_PASSWORD", "DemoPass123!")

        store, _ = Store.objects.get_or_create(
            code="DEMO-01",
            defaults={
                "name": "RafTakip Demo Market",
                "timezone": "Europe/Istanbul",
                "warning_days": 7,
                "critical_days": 3,
                "is_active": True,
            },
        )

        admin_user, created = User.objects.get_or_create(
            username="demo_admin",
            defaults={"role": User.Role.ADMIN, "is_staff": True},
        )
        if created:
            admin_user.set_password(demo_password)
            admin_user.save(update_fields=["password"])

        manager_user, created = User.objects.get_or_create(
            username="demo_manager",
            defaults={"role": User.Role.MANAGER, "store": store},
        )
        if created:
            manager_user.set_password(demo_password)
            manager_user.save(update_fields=["password"])

        staff_user, created = User.objects.get_or_create(
            username="demo_staff",
            defaults={"role": User.Role.STAFF, "store": store},
        )
        if created:
            staff_user.set_password(demo_password)
            staff_user.save(update_fields=["password"])

        dairy_cat, _ = Category.objects.get_or_create(
            store=store,
            name="Sut & Kahvaltilik",
        )
        snack_cat, _ = Category.objects.get_or_create(
            store=store,
            name="Atistirmalik",
        )

        milk, _ = Product.objects.get_or_create(
            store=store,
            barcode="8690000000017",
            defaults={
                "category": dairy_cat,
                "name": "Gunluk Sut 1L",
                "sku": "SUT-1L",
                "unit": "adet",
            },
        )
        yogurt, _ = Product.objects.get_or_create(
            store=store,
            barcode="8690000000024",
            defaults={
                "category": dairy_cat,
                "name": "Suzme Yogurt 500g",
                "sku": "YOG-500",
                "unit": "adet",
            },
        )
        biscuit, _ = Product.objects.get_or_create(
            store=store,
            barcode="8690000000031",
            defaults={
                "category": snack_cat,
                "name": "Tam Bugday Biskuvi",
                "sku": "BIS-120",
                "unit": "paket",
            },
        )

        today = timezone.localdate()
        lot_specs = [
            (milk, "LOT-MILK-CRIT", today + timedelta(days=2), 12),
            (yogurt, "LOT-YOG-WARN", today + timedelta(days=5), 20),
            (biscuit, "LOT-BISC-OK", today + timedelta(days=20), 40),
        ]

        created_lots: list[LotBatch] = []
        for product, lot_number, exp_date, qty in lot_specs:
            existing = LotBatch.objects.filter(
                store=store, product=product, lot_number=lot_number
            ).first()
            if existing is None:
                lot_batch, _ = intake_lot(
                    actor=manager_user,
                    store=store,
                    product=product,
                    lot_number=lot_number,
                    expiration_date=exp_date,
                    quantity=qty,
                    reason="Demo baslangic kabulu",
                )
                created_lots.append(lot_batch)
            else:
                created_lots.append(existing)

        scan_store_expiry_alerts(store, actor=manager_user)

        critical_lot = created_lots[0]
        if not StaffTask.objects.filter(store=store, lot_batch=critical_lot).exists():
            create_staff_task(
                actor=manager_user,
                store=store,
                lot_batch=critical_lot,
                task_type=StaffTask.TaskType.PULL_FORWARD,
                assigned_to=staff_user,
                note="SKT kritik seviyede, raf onune alinmali.",
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data ready for store {store.code} (lots={len(created_lots)})."
            )
        )
