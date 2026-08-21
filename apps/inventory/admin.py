from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from apps.inventory.models import Inventory, StockTransaction

class StockTransactionInline(admin.TabularInline):
    model = StockTransaction
    extra = 0
    readonly_fields = ("transaction_type", "quantity", "reference_id", "balance_after", "notes", "created_at")
    can_delete = False


class LowStockFilter(admin.SimpleListFilter):
    title = _("Stock Health")
    parameter_name = "stock_health"

    def lookups(self, request, model_admin):
        return (
            ("low", _("Low Stock (< Threshold)")),
            ("out", _("Out of Stock (0)")),
            ("healthy", _("Healthy Stock")),
        )

    def queryset(self, request, queryset):
        if self.value() == "low":
            return queryset.filter(quantity_available__gt=0, quantity_available__lte=5)
        elif self.value() == "out":
            return queryset.filter(quantity_available=0)
        elif self.value() == "healthy":
            return queryset.filter(quantity_available__gt=5)
        return queryset


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = (
        "sku",
        "product",
        "variant",
        "vendor",
        "quantity_available",
        "quantity_reserved",
        "quantity_sold",
        "total_stock",
        "low_stock_threshold",
        "updated_at",
    )
    list_filter = (LowStockFilter, "vendor", "product__category")
    search_fields = ("sku", "product__name", "variant__name", "vendor__store_name")
    readonly_fields = ("quantity_reserved", "quantity_sold", "created_at", "updated_at")
    inlines = [StockTransactionInline]


@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ("inventory", "transaction_type", "quantity", "reference_id", "balance_after", "created_at")
    list_filter = ("transaction_type", "created_at")
    search_fields = ("inventory__sku", "reference_id", "notes")
    readonly_fields = ("inventory", "transaction_type", "quantity", "reference_id", "balance_after", "notes", "created_at")
