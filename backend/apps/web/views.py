"""Django Template + HTMX views for the RafTakip manager web panel."""

from __future__ import annotations

import csv

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.inventory.expiry_service import acknowledge_expiry_alert, scan_store_expiry_alerts
from apps.inventory.models import ExpiryAlert, LotBatch
from apps.inventory.services import adjust_lot_stock, fefo_stock_out, intake_lot
from apps.tasks.models import StaffTask
from apps.tasks.services import create_staff_task, transition_staff_task_status
from apps.web.forms import (
    FefoStockOutForm,
    LotIntakeForm,
    StaffTaskCreateForm,
    StockAdjustForm,
    WebLoginForm,
)
from apps.web.permissions import user_can_access_web, web_role_required
from apps.web.services import (
    get_dashboard_kpis,
    get_filtered_alerts,
    get_filtered_lots,
    get_filtered_tasks,
    get_store_categories,
    resolve_user_store,
    sanitize_csv_cell,
)

PAGE_SIZE = 15


def _is_htmx(request: HttpRequest) -> bool:
    return request.headers.get("HX-Request") == "true"


def _extract_error_text(exc: ValidationError | PermissionDenied | NotFound) -> str:
    detail = getattr(exc, "detail", exc)
    if isinstance(detail, dict):
        parts = []
        for field, val in detail.items():
            msg = val[0] if isinstance(val, list) and val else val
            parts.append(f"{field}: {msg}")
        return " | ".join(parts)
    if isinstance(detail, list) and detail:
        return str(detail[0])
    return str(detail)


def _default_home_url(user: User) -> str:
    if user.role in (User.Role.ADMIN, User.Role.MANAGER):
        return "web:dashboard"
    return "web:tasks"


@require_GET
def home_view(request: HttpRequest) -> HttpResponse:
    """Redirect authenticated users to their role home, others to login."""
    if not request.user.is_authenticated:
        return redirect("web:login")
    if not user_can_access_web(request.user):
        return render(
            request,
            "web/403.html",
            {"error_message": "Aktif mağaza veya rol atamanız bulunmuyor."},
            status=403,
        )
    return redirect(_default_home_url(request.user))


def login_view(request: HttpRequest) -> HttpResponse:
    """Session login view for web panel users."""
    if request.user.is_authenticated and user_can_access_web(request.user):
        return redirect(_default_home_url(request.user))

    form = WebLoginForm(request.POST or None)
    error_message = ""

    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["username"].strip(),
            password=form.cleaned_data["password"],
        )
        if user is None:
            error_message = "Kullanıcı adı veya şifre hatalı."
        elif not user_can_access_web(user):
            error_message = "Hesabınız pasif veya aktif bir mağazaya atanmamış."
        else:
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next") or ""
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect(_default_home_url(user))

    return render(
        request,
        "web/login.html",
        {
            "form": form,
            "error_message": error_message,
            "next": request.GET.get("next", ""),
        },
    )


@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    """Log out current session user and redirect to login."""
    logout(request)
    messages.info(request, "Oturumunuz güvenli şekilde kapatıldı.")
    return redirect("web:login")


def _build_alerts_context(request: HttpRequest) -> dict:
    level = request.GET.get("level", "")
    acknowledged = request.GET.get("acknowledged", "open")
    category_id = request.GET.get("category", "")
    query = request.GET.get("q", "")

    alerts_qs = get_filtered_alerts(
        request.user,
        level=level,
        acknowledged=acknowledged,
        category_id=category_id,
        query=query,
    )
    paginator = Paginator(alerts_qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    return {
        "page_obj": page_obj,
        "alerts": page_obj.object_list,
        "categories": get_store_categories(request.user),
        "level": level,
        "acknowledged": acknowledged,
        "category_id": category_id,
        "query": query,
        "query_suffix": params.urlencode(),
        "alert_levels": ExpiryAlert.AlertLevel.choices,
    }


@web_role_required(User.Role.ADMIN, User.Role.MANAGER)
@require_GET
def dashboard_view(request: HttpRequest) -> HttpResponse:
    """Manager dashboard: KPI cards -> Expiry risk alerts -> Open tasks."""
    alerts_ctx = _build_alerts_context(request)
    if _is_htmx(request):
        return render(request, "web/partials/_alerts_table.html", alerts_ctx)

    open_tasks = get_filtered_tasks(request.user).filter(
        status__in=[StaffTask.Status.PENDING, StaffTask.Status.IN_PROGRESS]
    )[:5]

    context = {
        "active_nav": "dashboard",
        "kpis": get_dashboard_kpis(request.user),
        "open_tasks": open_tasks,
        **alerts_ctx,
    }
    return render(request, "web/dashboard.html", context)


@web_role_required(User.Role.ADMIN, User.Role.MANAGER)
@require_POST
def alert_scan_view(request: HttpRequest) -> HttpResponse:
    """Trigger idempotent expiry scan for the user's active store."""
    store = resolve_user_store(request.user)
    if store is None:
        messages.error(request, "Tarama yapılacak aktif mağaza bulunamadı.")
    else:
        result = scan_store_expiry_alerts(store, actor=request.user)
        messages.success(
            request,
            (
                f"SKT taraması tamamlandı: {result.alerts_created} yeni uyarı, "
                f"{result.alerts_skipped} mevcut uyarı."
            ),
        )

    if _is_htmx(request):
        alerts_ctx = _build_alerts_context(request)
        return render(request, "web/partials/_alerts_table.html", alerts_ctx)
    return redirect("web:dashboard")


@web_role_required(User.Role.ADMIN, User.Role.MANAGER)
@require_POST
def alert_acknowledge_view(request: HttpRequest, alert_id: int) -> HttpResponse:
    """Acknowledge an expiry alert with server-side store & role validation."""
    try:
        acknowledge_expiry_alert(alert_id=alert_id, actor=request.user)
        messages.success(request, "Uyarı onaylandı.")
    except (NotFound, PermissionDenied, ValidationError) as exc:
        messages.error(request, _extract_error_text(exc))

    if _is_htmx(request):
        alerts_ctx = _build_alerts_context(request)
        return render(request, "web/partials/_alerts_table.html", alerts_ctx)
    return redirect("web:dashboard")


def _build_tasks_context(request: HttpRequest) -> dict:
    status = request.GET.get("status", "")
    task_type = request.GET.get("task_type", "")
    query = request.GET.get("q", "")

    tasks_qs = get_filtered_tasks(
        request.user,
        status=status,
        task_type=task_type,
        query=query,
    )
    paginator = Paginator(tasks_qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    return {
        "page_obj": page_obj,
        "tasks": page_obj.object_list,
        "status": status,
        "task_type": task_type,
        "query": query,
        "query_suffix": params.urlencode(),
        "status_choices": StaffTask.Status.choices,
        "task_type_choices": StaffTask.TaskType.choices,
        "is_manager": request.user.role in (User.Role.ADMIN, User.Role.MANAGER),
    }


@web_role_required(User.Role.ADMIN, User.Role.MANAGER, User.Role.STAFF)
def tasks_view(request: HttpRequest) -> HttpResponse:
    """List tasks (all roles) and allow managers/admins to assign new tasks."""
    is_manager = request.user.role in (User.Role.ADMIN, User.Role.MANAGER)
    form = StaffTaskCreateForm(request.POST or None, user=request.user) if is_manager else None

    if request.method == "POST":
        if not is_manager:
            return render(
                request,
                "web/403.html",
                {"error_message": "Görev atama yetkisi yalnızca yönetici veya adminlerdedir."},
                status=403,
            )
        if form is not None and form.is_valid():
            try:
                create_staff_task(
                    actor=request.user,
                    lot_batch=form.cleaned_data["lot_batch"],
                    task_type=form.cleaned_data["task_type"],
                    assigned_to=form.cleaned_data["assigned_to"],
                    note=form.cleaned_data["note"],
                )
                messages.success(request, "Personel görevi oluşturuldu.")
                return redirect("web:tasks")
            except (ValidationError, PermissionDenied, NotFound) as exc:
                form.add_error(None, _extract_error_text(exc))

    tasks_ctx = _build_tasks_context(request)
    if _is_htmx(request) and request.method == "GET":
        return render(request, "web/partials/_tasks_table.html", tasks_ctx)

    return render(
        request,
        "web/tasks.html",
        {
            "active_nav": "tasks",
            "form": form,
            **tasks_ctx,
        },
    )


@web_role_required(User.Role.ADMIN, User.Role.MANAGER, User.Role.STAFF)
@require_POST
def task_transition_view(request: HttpRequest, task_id: int) -> HttpResponse:
    """Transition task status via domain service."""
    new_status = request.POST.get("new_status", "")
    try:
        transition_staff_task_status(
            actor=request.user,
            task_id=task_id,
            new_status=new_status,
        )
        messages.success(request, "Görev durumu güncellendi.")
    except (NotFound, PermissionDenied, ValidationError) as exc:
        messages.error(request, _extract_error_text(exc))

    if _is_htmx(request):
        tasks_ctx = _build_tasks_context(request)
        return render(request, "web/partials/_tasks_table.html", tasks_ctx)
    return redirect("web:tasks")


def _build_inventory_context(request: HttpRequest) -> dict:
    status = request.GET.get("status", "")
    category_id = request.GET.get("category", "")
    query = request.GET.get("q", "")
    sort = request.GET.get("sort", "fefo")

    lots_qs = get_filtered_lots(
        request.user,
        status=status,
        category_id=category_id,
        query=query,
        sort=sort,
    )
    paginator = Paginator(lots_qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    return {
        "page_obj": page_obj,
        "lots": page_obj.object_list,
        "categories": get_store_categories(request.user),
        "status": status,
        "category_id": category_id,
        "query": query,
        "sort": sort,
        "query_suffix": params.urlencode(),
        "lot_statuses": LotBatch.Status.choices,
    }


@web_role_required(User.Role.ADMIN, User.Role.MANAGER)
def inventory_view(request: HttpRequest) -> HttpResponse:
    """Inventory & FEFO management screen for managers and admins."""
    intake_form = LotIntakeForm(
        request.POST if request.POST.get("action") == "intake" else None
    )
    fefo_form = FefoStockOutForm(
        request.POST if request.POST.get("action") == "fefo_out" else None
    )
    adjust_form = StockAdjustForm(
        request.POST if request.POST.get("action") == "adjust" else None,
        user=request.user,
    )

    if request.method == "POST":
        action = request.POST.get("action", "")
        store = resolve_user_store(request.user)

        if action == "intake" and intake_form.is_valid():
            try:
                lot, _ = intake_lot(
                    actor=request.user,
                    barcode=intake_form.cleaned_data["barcode"],
                    lot_number=intake_form.cleaned_data["lot_number"],
                    expiration_date=intake_form.cleaned_data["expiration_date"],
                    quantity=intake_form.cleaned_data["quantity"],
                    store=store,
                    reason=intake_form.cleaned_data["reason"],
                )
                messages.success(
                    request,
                    f"LOT kabulü kaydedildi: {lot.product.name} ({lot.lot_number}).",
                )
                return redirect("web:inventory")
            except (ValidationError, PermissionDenied, NotFound) as exc:
                intake_form.add_error(None, _extract_error_text(exc))

        elif action == "fefo_out" and fefo_form.is_valid():
            try:
                updated_lots, _ = fefo_stock_out(
                    actor=request.user,
                    barcode=fefo_form.cleaned_data["barcode"],
                    quantity=fefo_form.cleaned_data["quantity"],
                    store=store,
                    reason=fefo_form.cleaned_data["reason"],
                )
                lot_names = ", ".join(lot.lot_number for lot in updated_lots)
                messages.success(
                    request,
                    f"FEFO çıkışı tamamlandı. Etkilenen partiler: {lot_names}.",
                )
                return redirect("web:inventory")
            except (ValidationError, PermissionDenied, NotFound) as exc:
                fefo_form.add_error(None, _extract_error_text(exc))

        elif action == "adjust" and adjust_form.is_valid():
            try:
                lot, _ = adjust_lot_stock(
                    actor=request.user,
                    lot_batch=adjust_form.cleaned_data["lot_batch"],
                    direction=adjust_form.cleaned_data["direction"],
                    quantity=adjust_form.cleaned_data["quantity"],
                    movement_type=adjust_form.cleaned_data["movement_type"],
                    reason=adjust_form.cleaned_data["reason"],
                )
                messages.success(
                    request,
                    f"Stok güncellendi: {lot.lot_number} (Kalan: {lot.remaining_quantity}).",
                )
                return redirect("web:inventory")
            except (ValidationError, PermissionDenied, NotFound) as exc:
                adjust_form.add_error(None, _extract_error_text(exc))

    inventory_ctx = _build_inventory_context(request)
    if _is_htmx(request) and request.method == "GET":
        return render(request, "web/partials/_lots_table.html", inventory_ctx)

    return render(
        request,
        "web/inventory.html",
        {
            "active_nav": "inventory",
            "intake_form": intake_form,
            "fefo_form": fefo_form,
            "adjust_form": adjust_form,
            **inventory_ctx,
        },
    )


@web_role_required(User.Role.ADMIN, User.Role.MANAGER)
@require_GET
def expiry_waste_csv_view(request: HttpRequest) -> HttpResponse:
    """Export store-scoped lot expiry and remaining stock report as UTF-8 CSV."""
    lots = get_filtered_lots(
        request.user,
        status=request.GET.get("status", ""),
        category_id=request.GET.get("category", ""),
        query=request.GET.get("q", ""),
        sort="fefo",
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="raftakip_skt_stok_raporu.csv"'
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow(
        [
            "Mağaza",
            "Kategori",
            "Barkod",
            "Ürün Adı",
            "LOT No",
            "SKT",
            "Durum",
            "Başlangıç Adet",
            "Kalan Adet",
            "Birim",
        ]
    )
    for lot in lots:
        writer.writerow(
            [
                sanitize_csv_cell(lot.store.code),
                sanitize_csv_cell(lot.product.category.name),
                sanitize_csv_cell(lot.product.barcode),
                sanitize_csv_cell(lot.product.name),
                sanitize_csv_cell(lot.lot_number),
                lot.expiration_date.strftime("%d.%m.%Y"),
                sanitize_csv_cell(lot.get_status_display()),
                lot.initial_quantity,
                lot.remaining_quantity,
                sanitize_csv_cell(lot.product.unit),
            ]
        )
    return response
