import uuid
from decimal import Decimal
from typing import Optional, Dict, Any
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.orders.models import Order
from apps.orders.services import confirm_order_payment, cancel_order
from apps.payments.models import Payment, PaymentWebhookLog

@transaction.atomic
def initialize_payment(
    *,
    order: Order,
    payment_method: str = Payment.PaymentMethod.COD,
    idempotency_key: Optional[str] = None,
) -> Payment:
    """
    Initializes a payment record for an order or retrieves an existing one with matching idempotency.
    """
    if hasattr(order, "payment") and order.payment:
        payment = order.payment
        if payment.payment_status == Payment.PaymentStatus.SUCCESS:
            raise ValidationError(_("This order has already been paid for."))
        payment.payment_method = payment_method
        payment.save(update_fields=["payment_method", "updated_at"])
        return payment

    idemp_key = idempotency_key or str(uuid.uuid4())
    
    # Generate mock gateway order ID if online gateway
    gateway_order_id = ""
    if payment_method == Payment.PaymentMethod.RAZORPAY:
        gateway_order_id = f"order_rzp_{uuid.uuid4().hex[:14]}"
    elif payment_method == Payment.PaymentMethod.STRIPE:
        gateway_order_id = f"pi_stripe_{uuid.uuid4().hex[:14]}"

    payment = Payment.objects.create(
        order=order,
        payment_method=payment_method,
        payment_status=Payment.PaymentStatus.PENDING,
        amount=order.grand_total,
        currency="INR",
        idempotency_key=idemp_key,
        gateway_order_id=gateway_order_id,
    )
    return payment


@transaction.atomic
def verify_and_confirm_payment(
    *,
    order: Order,
    transaction_id: str,
    gateway_order_id: str = "",
    signature: str = "",
    raw_response: Optional[Dict[str, Any]] = None,
) -> Payment:
    """
    Confirms valid payment received from gateway:
    1. Updates Payment record to SUCCESS.
    2. Calls order service `confirm_order_payment` to shift reserved stock to sold.
    3. Guarantees idempotent execution (ignores duplicate confirmations).
    """
    payment, _ = Payment.objects.select_for_update().get_or_create(
        order=order,
        defaults={
            "amount": order.grand_total,
            "payment_method": order.payment_method,
        }
    )

    if payment.payment_status == Payment.PaymentStatus.SUCCESS:
        # Already confirmed idempotently
        return payment

    payment.payment_status = Payment.PaymentStatus.SUCCESS
    payment.transaction_id = transaction_id
    if gateway_order_id:
        payment.gateway_order_id = gateway_order_id
    if signature:
        payment.signature = signature
    if raw_response:
        payment.raw_response = raw_response

    payment.save(update_fields=["payment_status", "transaction_id", "gateway_order_id", "signature", "raw_response", "updated_at"])

    # Finalize Order & Stock in apps.orders
    confirm_order_payment(order=order, payment_reference=transaction_id)
    return payment


@transaction.atomic
def handle_payment_failure(
    *,
    order: Order,
    error_message: str = "Payment was declined or timed out",
    raw_response: Optional[Dict[str, Any]] = None,
) -> Payment:
    """
    Handles payment failure:
    1. Sets Payment status to FAILED with error message.
    2. Cancels order and safely releases reserved units back to available stock.
    """
    payment, _ = Payment.objects.select_for_update().get_or_create(
        order=order,
        defaults={
            "amount": order.grand_total,
            "payment_method": order.payment_method,
        }
    )

    payment.payment_status = Payment.PaymentStatus.FAILED
    payment.failure_reason = error_message
    if raw_response:
        payment.raw_response = raw_response
    payment.save(update_fields=["payment_status", "failure_reason", "raw_response", "updated_at"])

    # Cancel order and return reserved stock
    cancel_order(order=order, cancelled_by=order.user, reason=f"Payment Failed: {error_message}")
    return payment


@transaction.atomic
def process_gateway_webhook(
    *,
    gateway: str,
    event_id: str,
    event_type: str,
    payload: Dict[str, Any],
) -> PaymentWebhookLog:
    """
    Processes incoming asynchronous webhook from payment gateway with replay and duplicate protection.
    """
    # 1. Idempotency Check
    if event_id and PaymentWebhookLog.objects.filter(gateway=gateway, event_id=event_id, is_processed=True).exists():
        log = PaymentWebhookLog.objects.get(gateway=gateway, event_id=event_id)
        return log

    log = PaymentWebhookLog.objects.create(
        gateway=gateway,
        event_id=event_id,
        event_type=event_type,
        payload=payload,
    )

    try:
        order_number = payload.get("order_number") or payload.get("notes", {}).get("order_number")
        if order_number:
            order = Order.objects.filter(order_number=order_number).first()
            if order:
                if event_type in ["payment.captured", "charge.succeeded", "payment_intent.succeeded"]:
                    tx_id = payload.get("payment_id") or payload.get("id") or f"tx_{uuid.uuid4().hex[:12]}"
                    verify_and_confirm_payment(
                        order=order,
                        transaction_id=tx_id,
                        raw_response=payload,
                    )
                elif event_type in ["payment.failed", "charge.failed"]:
                    err_msg = payload.get("error_description") or "Gateway reported payment failure"
                    handle_payment_failure(order=order, error_message=err_msg, raw_response=payload)

        log.is_processed = True
        log.processed_at = timezone.now()
        log.save(update_fields=["is_processed", "processed_at"])
    except Exception as e:
        log.error_message = str(e)
        log.save(update_fields=["error_message"])

    return log
