from rest_framework import serializers
from apps.promotions.models import Coupon, CouponUsage

class CouponSerializer(serializers.ModelSerializer):
    discount_type_display = serializers.CharField(source="get_discount_type_display", read_only=True)
    vendor_store_name = serializers.CharField(source="vendor.store_name", read_only=True, default=None)
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    is_valid_now = serializers.BooleanField(read_only=True)

    class Meta:
        model = Coupon
        fields = [
            "id",
            "code",
            "title",
            "discount_type",
            "discount_type_display",
            "discount_value",
            "min_purchase_amount",
            "max_discount_amount",
            "vendor",
            "vendor_store_name",
            "category",
            "category_name",
            "valid_from",
            "valid_to",
            "usage_limit_total",
            "usage_limit_per_user",
            "used_count",
            "is_valid_now",
            "is_active",
        ]


class ApplyCouponSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=30)
