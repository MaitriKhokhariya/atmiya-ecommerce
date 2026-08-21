from django.contrib import admin
from apps.payments.models import Payment, PaymentWebhookLog

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order",
        "payment_method",
        "payment_status",
        "amount",
        "currency",
        "transaction_id",
        "created_at",
    )
    list_filter = ("payment_status", "payment_method", "created_at")
    search_fields = ("order__order_number", "transaction_id", "gateway_order_id", "idempotency_key")
    readonly_fields = ("created_at", "updated_at")


@admin.register(PaymentWebhookLog)
class PaymentWebhookLogAdmin(admin.ModelAdmin):
    list_display = ("id", "gateway", "event_id", "event_type", "is_processed", "processed_at", "created_at")
    list_filter = ("gateway", "is_processed", "created_at")
    search_fields = ("event_id", "event_type", "error_message")
    readonly_fields = ("created_at",)
