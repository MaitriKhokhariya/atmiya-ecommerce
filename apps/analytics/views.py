from django.shortcuts import render, redirect
from django.views.generic import View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _

from apps.analytics.selectors import (
    get_platform_executive_kpis,
    get_vendor_leaderboard,
    get_category_revenue_distribution,
    get_platform_sales_velocity,
    get_platform_order_status_distribution,
)
from apps.analytics.services import (
    generate_orders_csv_report,
    generate_vendor_payouts_csv_report,
)

class AdminOnlyMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and (self.request.user.is_staff or self.request.user.is_superuser or self.request.user.is_platform_admin)

    def handle_no_permission(self):
        messages.error(self.request, _("Access restricted to platform administrators."))
        return redirect("catalog:home")


class PlatformDashboardView(AdminOnlyMixin, View):
    """
    Marketplace Superadmin Command Center.
    Visualizes total GMV, platform commission, vendor leaderboards, category distributions, and CSV export triggers.
    """
    template_name = "analytics/dashboard.html"

    def get(self, request, *args, **kwargs):
        kpis = get_platform_executive_kpis()
        leaderboard = get_vendor_leaderboard(limit=10)
        category_dist = get_category_revenue_distribution()
        sales_velocity = get_platform_sales_velocity(days=7)
        order_funnel = get_platform_order_status_distribution()

        context = {
            "kpis": kpis,
            "leaderboard": leaderboard,
            "category_dist": category_dist,
            "sales_velocity": sales_velocity,
            "order_funnel": order_funnel,
        }
        return render(request, self.template_name, context)


class ExportOrdersCsvView(AdminOnlyMixin, View):
    """
    Generates downloadable CSV for all orders.
    """
    def get(self, request, *args, **kwargs):
        return generate_orders_csv_report()


class ExportVendorPayoutsCsvView(AdminOnlyMixin, View):
    """
    Generates downloadable CSV for vendor payouts.
    """
    def get(self, request, *args, **kwargs):
        return generate_vendor_payouts_csv_report()
