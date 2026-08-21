from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import View, ListView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _

from apps.vendors.selectors import get_vendor_by_user
from apps.inventory.models import Inventory, StockTransaction
from apps.inventory.selectors import (
    get_vendor_inventories,
    get_low_stock_inventories,
    get_out_of_stock_inventories,
    get_inventory_transactions,
)
from apps.inventory.services import restock_inventory, adjust_stock

class VendorInventoryListView(LoginRequiredMixin, View):
    """
    Vendor portal view for managing catalog inventory, stock alerts, and inward batches.
    """
    template_name = "inventory/vendor_inventory_list.html"

    def get(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            messages.warning(request, _("You must have an active vendor profile to access inventory management."))
            return redirect("vendors:apply")

        filter_type = request.GET.get("filter", "all")
        if filter_type == "low":
            inventories = get_low_stock_inventories(vendor=vendor)
        elif filter_type == "out":
            inventories = get_out_of_stock_inventories(vendor=vendor)
        else:
            inventories = get_vendor_inventories(vendor=vendor)

        low_count = get_low_stock_inventories(vendor=vendor).count()
        out_count = get_out_of_stock_inventories(vendor=vendor).count()
        total_count = Inventory.objects.filter(vendor=vendor).count()

        context = {
            "vendor": vendor,
            "inventories": inventories,
            "filter_type": filter_type,
            "low_count": low_count,
            "out_count": out_count,
            "total_count": total_count,
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        action = request.POST.get("action")
        inventory_id = request.POST.get("inventory_id")
        inventory = get_object_or_404(Inventory, id=inventory_id, vendor=vendor)

        if action == "restock":
            try:
                qty = int(request.POST.get("quantity", 0))
                notes = request.POST.get("notes", "Vendor web restock")
                restock_inventory(inventory_id=inventory.id, quantity=qty, notes=notes)
                messages.success(request, _(f"Successfully added {qty} units to {inventory.sku}."))
            except Exception as e:
                messages.error(request, str(e))
        elif action == "adjust":
            try:
                new_qty = int(request.POST.get("new_quantity", 0))
                reason = request.POST.get("reason", "Vendor stock count audit")
                adjust_stock(inventory_id=inventory.id, new_quantity=new_qty, notes=reason)
                messages.success(request, _(f"Stock adjusted for {inventory.sku} to {new_qty} units."))
            except Exception as e:
                messages.error(request, str(e))

        return redirect("inventory:vendor_inventory_list")


class InventoryAuditLogView(LoginRequiredMixin, View):
    """
    Shows the complete transaction history / audit ledger for a specific SKU.
    """
    template_name = "inventory/inventory_audit_log.html"

    def get(self, request, pk, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        inventory = get_object_or_404(Inventory, pk=pk, vendor=vendor)
        transactions = get_inventory_transactions(inventory)

        return render(request, self.template_name, {
            "vendor": vendor,
            "inventory": inventory,
            "transactions": transactions,
        })
