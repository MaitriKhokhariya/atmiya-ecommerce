from django.contrib import admin
from apps.orders.models import Order, SubOrder, OrderItem, OrderStatusHistory

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "variant", "product_name", "variant_name", "sku", "unit_price", "quantity", "tax_percentage", "total_price")
    can_delete = False


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ("status", "notes", "changed_by", "created_at")
    can_delete = False


class SubOrderInline(admin.StackedInline):
    model = SubOrder
    extra = 0
    readonly_fields = ("sub_order_number", "vendor", "status", "total_amount", "commission_amount", "vendor_payout", "courier_partner", "tracking_number", "shipped_at", "delivered_at")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "user",
        "status",
        "payment_status",
        "payment_method",
        "subtotal",
        "discount_total",
        "coupon_discount",
        "grand_total",
        "shipping_city",
        "created_at",
    )
    list_filter = ("status", "payment_status", "payment_method", "created_at")
    search_fields = ("order_number", "user__email", "shipping_full_name", "shipping_phone")
    readonly_fields = ("order_number", "created_at", "updated_at", "paid_at")
    inlines = [SubOrderInline]


@admin.register(SubOrder)
class SubOrderAdmin(admin.ModelAdmin):
    list_display = (
        "sub_order_number",
        "order",
        "vendor",
        "status",
        "total_amount",
        "commission_amount",
        "vendor_payout",
        "courier_partner",
        "tracking_number",
        "created_at",
    )
    list_filter = ("status", "vendor", "created_at")
    search_fields = ("sub_order_number", "order__order_number", "vendor__store_name", "tracking_number")
    readonly_fields = ("sub_order_number", "created_at", "updated_at")
    inlines = [OrderItemInline, OrderStatusHistoryInline]
