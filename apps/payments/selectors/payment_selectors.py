from typing import Optional
from django.db.models import QuerySet
from apps.orders.models import Order
from apps.payments.models import Payment, PaymentWebhookLog

def get_payment_for_order(order: Order) -> Optional[Payment]:
    """
    Returns the payment record for an order.
    """
    return Payment.objects.filter(order=order).first()


def get_payment_by_transaction_id(transaction_id: str) -> Optional[Payment]:
    """
    Finds payment by transaction ID.
    """
    return Payment.objects.select_related("order__user").filter(transaction_id=transaction_id.strip()).first()


def get_recent_webhook_logs(limit: int = 50) -> QuerySet[PaymentWebhookLog]:
    """
    Returns recent payment gateway webhook logs.
    """
    return PaymentWebhookLog.objects.all().order_by("-created_at")[:limit]
