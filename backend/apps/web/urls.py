"""URL routes for the RafTakip web panel."""

from django.urls import path

from apps.web import views

app_name = "web"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("alerts/scan/", views.alert_scan_view, name="alert_scan"),
    path("alerts/<int:alert_id>/ack/", views.alert_acknowledge_view, name="alert_ack"),
    path("tasks/", views.tasks_view, name="tasks"),
    path("tasks/<int:task_id>/status/", views.task_transition_view, name="task_transition"),
    path("inventory/", views.inventory_view, name="inventory"),
    path("reports/expiry-waste.csv", views.expiry_waste_csv_view, name="expiry_waste_csv"),
]
