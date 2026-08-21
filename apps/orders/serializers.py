from rest_framework import serializers
from apps.orders.models import Order, SubOrder, OrderItem, OrderStatusHistory

class OrderStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(source="changed_by.get_full_name", read_only=True, default=None)

    class Meta:
        model = OrderStatusHistory
        fields = ["id", "status", "notes", "changed_by_name", "created_at"]


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "variant",
            "product_name",
            "variant_name",
            "sku",
            "unit_price",
            "quantity",
            "tax_percentage",
            "total_price",
        ]


class SubOrderSerializer(serializers.ModelSerializer):
    vendor_store_name = serializers.CharField(source="vendor.store_name", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = SubOrder
        fields = [
            "id",
            "sub_order_number",
            "vendor",
            "vendor_store_name",
            "status",
            "status_display",
            "subtotal",
            "discount_amount",
            "tax_amount",
            "shipping_amount",
            "total_amount",
            "commission_amount",
            "vendor_payout",
            "courier_partner",
            "tracking_number",
            "shipped_at",
            "delivered_at",
            "items",
            "status_history",
            "created_at",
        ]


class OrderSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    payment_status_display = serializers.CharField(source="get_payment_status_display", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    sub_orders = SubOrderSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "status",
            "status_display",
            "payment_status",
            "payment_status_display",
            "payment_method",
            "payment_method_display",
            "subtotal",
            "discount_total",
            "coupon_discount",
            "tax_total",
            "shipping_total",
            "grand_total",
            "shipping_full_name",
            "shipping_phone",
            "shipping_street_address",
            "shipping_apartment",
            "shipping_city",
            "shipping_state",
            "shipping_postal_code",
            "shipping_country",
            "applied_coupon_code",
            "customer_notes",
            "paid_at",
            "sub_orders",
            "created_at",
        ]


class CheckoutRequestSerializer(serializers.Serializer):
    shipping_address_id = serializers.IntegerField()
    payment_method = serializers.ChoiceField(choices=Order.PaymentMethod.choices, default=Order.PaymentMethod.COD)
    customer_notes = serializers.CharField(required=False, allow_blank=True)


class UpdateSubOrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=SubOrder.SubOrderStatus.choices)
    notes = serializers.CharField(required=False, allow_blank=True)
    tracking_number = serializers.CharField(required=False, allow_blank=True)
    courier_partner = serializers.CharField(required=False, allow_blank=True)
