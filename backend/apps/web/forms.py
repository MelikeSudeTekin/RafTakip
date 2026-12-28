"""Django forms for RafTakip web dashboard."""

from __future__ import annotations

from django import forms

from apps.accounts.models import User
from apps.accounts.permissions import filter_queryset_by_store
from apps.inventory.models import LotBatch, StockMovement
from apps.tasks.models import StaffTask


class WebLoginForm(forms.Form):
    """Accessible login form for session authentication."""

    username = forms.CharField(
        label="Kullanıcı adı",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "autocomplete": "username",
                "placeholder": "ornek.yonetici",
            }
        ),
    )
    password = forms.CharField(
        label="Şifre",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "autocomplete": "current-password",
                "placeholder": "••••••••",
            }
        ),
    )


class StaffTaskCreateForm(forms.Form):
    """Single-column form to assign a staff task on a lot batch."""

    lot_batch = forms.ModelChoiceField(
        label="LOT / Parti",
        queryset=LotBatch.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    task_type = forms.ChoiceField(
        label="Görev türü",
        choices=StaffTask.TaskType.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    assigned_to = forms.ModelChoiceField(
        label="Atanan personel",
        queryset=User.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    note = forms.CharField(
        label="Not",
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 2,
                "placeholder": "Örn: Raf önüne alınacak / SKT kontrolü yapılacak",
            }
        ),
    )

    def __init__(self, *args, user: User, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["lot_batch"].queryset = filter_queryset_by_store(
            LotBatch.objects.select_related("product").filter(remaining_quantity__gt=0),
            user,
        ).order_by("expiration_date", "id")
        users_qs = User.objects.filter(is_active=True)
        if user.role != User.Role.ADMIN:
            users_qs = users_qs.filter(store_id=user.store_id)
        self.fields["assigned_to"].queryset = users_qs.order_by("username", "id")


class LotIntakeForm(forms.Form):
    """Form for receiving a new product lot/batch."""

    barcode = forms.CharField(
        label="Ürün barkodu",
        max_length=64,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Örn: 869000000001"}
        ),
    )
    lot_number = forms.CharField(
        label="LOT / Parti numarası",
        max_length=64,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Örn: LOT-2026-01"}
        ),
    )
    expiration_date = forms.DateField(
        label="Son kullanma tarihi (SKT)",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    quantity = forms.IntegerField(
        label="Gelen adet",
        min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "1", "placeholder": "10"}),
    )
    reason = forms.CharField(
        label="Açıklama (isteğe bağlı)",
        max_length=255,
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Örn: Haftalık sevkiyat kabulü"}
        ),
    )


class FefoStockOutForm(forms.Form):
    """Form for deterministic FEFO stock deduction."""

    barcode = forms.CharField(
        label="Ürün barkodu",
        max_length=64,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Örn: 869000000001"}
        ),
    )
    quantity = forms.IntegerField(
        label="Çıkış adedi",
        min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "1", "placeholder": "1"}),
    )
    reason = forms.CharField(
        label="İşlem açıklaması",
        max_length=255,
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Örn: Kasa / manuel stok çıkışı"}
        ),
    )


class StockAdjustForm(forms.Form):
    """Form for audited manual stock adjustment or waste/quarantine."""

    DIRECTION_CHOICES = (
        ("DECREASE", "Azalt (Fire / Düzeltme)"),
        ("INCREASE", "Artır (Sayım Düzeltmesi)"),
    )
    MOVEMENT_CHOICES = (
        (StockMovement.MovementType.ADJUSTMENT, "Stok Düzeltmesi"),
        (StockMovement.MovementType.WASTE, "Fire / Raftan Ayırma"),
    )

    lot_batch = forms.ModelChoiceField(
        label="LOT / Parti",
        queryset=LotBatch.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    direction = forms.ChoiceField(
        label="İşlem yönü",
        choices=DIRECTION_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    movement_type = forms.ChoiceField(
        label="Hareket türü",
        choices=MOVEMENT_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    quantity = forms.IntegerField(
        label="Adet",
        min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
    )
    reason = forms.CharField(
        label="Gerekçe (zorunlu)",
        max_length=255,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Örn: SKT geçmiş ürün raftan ayrıldı"}
        ),
    )

    def __init__(self, *args, user: User, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["lot_batch"].queryset = filter_queryset_by_store(
            LotBatch.objects.select_related("product"),
            user,
        ).order_by("expiration_date", "id")
