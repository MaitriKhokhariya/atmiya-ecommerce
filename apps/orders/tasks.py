import logging
from datetime import timedelta
from celery import shared_task
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings

from apps.orders.models import Order, SubOrder
from apps.orders.services import cancel_order

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_order_confirmation_email_task(self, order_id: int):
    """
    Asynchronously dispatches transactional order confirmation email to customer.
    """
    try:
        order = Order.objects.select_related("user").prefetch_related("sub_orders__items").get(id=order_id)
        recipient = order.user.email if order.user else None
        if not recipient:
            return f"Order #{order.order_number} has no associated email."

        subject = f"Atmiya Order Confirmation - #{order.order_number}"
        message = (
            f"Dear {order.shipping_full_name},\n\n"
            f"Thank you for your order on Atmiya Marketplace!\n"
            f"Order Number: {order.order_number}\n"
            f"Total Amount: INR {order.grand_total}\n"
            f"Payment Method: {order.get_payment_method_display()}\n\n"
            f"Your order is currently being prepared by our sellers.\n"
            f"You can track your order status anytime in Your Account > Returns & Orders.\n\n"
            f"Warm regards,\n"
            f"Atmiya Team"
        )
        send_mail(
            subject=subject,
            message=message,
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@atmiya.com"),
            recipient_list=[recipient],
            fail_silently=False,
        )
        return f"Order confirmation email sent to {recipient} for #{order.order_number}"
    except Order.DoesNotExist:
        logger.error(f"Order with ID {order_id} does not exist.")
        return f"Order {order_id} not found."
    except Exception as exc:
        logger.error(f"Error sending order confirmation for #{order_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_vendor_order_notification_task(self, sub_order_id: int):
    """
    Asynchronously notifies vendor storefront when a new sub-order is placed.
    """
    try:
        sub_order = SubOrder.objects.select_related("vendor__user", "order").get(id=sub_order_id)
        vendor_email = sub_order.vendor.support_email or sub_order.vendor.user.email

        subject = f"New Seller Order Received - SubOrder #{sub_order.sub_order_number}"
        message = (
            f"Hello {sub_order.vendor.store_name},\n\n"
            f"You have received a new customer order on Atmiya Marketplace!\n"
            f"Sub-Order Number: {sub_order.sub_order_number}\n"
            f"Items Count: {sub_order.items_count}\n"
            f"Vendor Net Payout: INR {sub_order.vendor_payout}\n\n"
            f"Please navigate to Seller Central > Store Orders to process packing and enter tracking details.\n\n"
            f"Atmiya Seller Support"
        )
        send_mail(
            subject=subject,
            message=message,
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@atmiya.com"),
            recipient_list=[vendor_email],
            fail_silently=False,
        )
        return f"Vendor notification sent to {vendor_email} for #{sub_order.sub_order_number}"
    except Exception as exc:
        logger.error(f"Error notifying vendor for suborder #{sub_order_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task
def auto_cancel_unpaid_orders_task(expiry_minutes: int = 30):
    """
    Periodic job: Finds online orders left in PENDING payment status for > 30 minutes,
    cancels them, and safely returns reserved stock to available inventory.
    """
    cutoff_time = timezone.now() - timedelta(minutes=expiry_minutes)
    
    abandoned_orders = Order.objects.filter(
        payment_status=Order.PaymentStatus.PENDING,
        status=Order.OrderStatus.PENDING,
        created_at__lte=cutoff_time,
    ).exclude(payment_method=Order.PaymentMethod.COD)

    cancelled_count = 0
    for order in abandoned_orders:
        try:
            cancel_order(
                order=order,
                cancelled_by=None,
                reason="Automatic cancellation: Payment timeout exceeded 30 minutes"
            )
            cancelled_count += 1
            logger.info(f"Auto-cancelled unpaid order #{order.order_number}")
        except Exception as e:
            logger.error(f"Failed to auto-cancel order #{order.order_number}: {e}")

    return f"Successfully auto-cancelled {cancelled_count} abandoned unpaid orders."
