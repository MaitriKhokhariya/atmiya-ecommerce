from django.urls import path
from apps.analytics import views
from apps.analytics import api_views

app_name = "analytics"

urlpatterns = [
    # Web UI
    path("dashboard/", views.PlatformDashboardView.as_view(), name="dashboard"),
    path("export/orders/", views.ExportOrdersCsvView.as_view(), name="export_orders"),
    path("export/payouts/", views.ExportVendorPayoutsCsvView.as_view(), name="export_payouts"),

    # REST APIs
    path("api/platform/kpis/", api_views.APIPlatformKpiView.as_view(), name="api_platform_kpis"),
    path("api/platform/vendors/leaderboard/", api_views.APIVendorLeaderboardView.as_view(), name="api_vendor_leaderboard"),
    path("api/platform/categories/revenue/", api_views.APICategoryRevenueView.as_view(), name="api_category_revenue"),
]
