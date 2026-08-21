from rest_framework import serializers
from apps.payments.models import Payment, PaymentWebhookLog

class PaymentSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    payment_status_display = serializers.CharField(source="get_payment_status_display", read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "order_number",
            "payment_method",
            "payment_method_display",
            "payment_status",
            "payment_status_display",
            "amount",
            "currency",
            "transaction_id",
            "gateway_order_id",
            "idempotency_key",
            "failure_reason",
            "created_at",
            "updated_at",
        ]


class VerifyPaymentRequestSerializer(serializers.Serializer):
    order_number = serializers.CharField()
    transaction_id = serializers.CharField()
    gateway_order_id = serializers.CharField(required=False, allow_blank=True)
    signature = serializers.CharField(required=False, allow_blank=True)


class WebhookPayloadSerializer(serializers.Serializer):
    event = serializers.CharField()
    payload = serializers.DictField()
