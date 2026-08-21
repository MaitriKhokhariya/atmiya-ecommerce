from django.contrib import admin
from apps.promotions.models import Coupon, CouponUsage

class CouponUsageInline(admin.TabularInline):
    model = CouponUsage
    extra = 0
    readonly_fields = ("user", "order_reference", "discount_amount", "used_at")
    can_delete = False


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "title",
        "discount_type",
        "discount_value",
        "min_purchase_amount",
        "max_discount_amount",
        "vendor",
        "category",
        "used_count",
        "usage_limit_total",
        "valid_to",
        "is_active",
    )
    list_filter = ("discount_type", "is_active", "vendor", "category", "valid_from", "valid_to")
    search_fields = ("code", "title")
    readonly_fields = ("used_count", "created_at", "updated_at")
    inlines = [CouponUsageInline]


@admin.register(CouponUsage)
class CouponUsageAdmin(admin.ModelAdmin):
    list_display = ("coupon", "user", "order_reference", "discount_amount", "used_at")
    list_filter = ("coupon", "used_at")
    search_fields = ("coupon__code", "user__email", "order_reference")
    readonly_fields = ("coupon", "user", "order_reference", "discount_amount", "used_at")
