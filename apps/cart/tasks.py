import logging
from datetime import timedelta
from celery import shared_task
from django.utils import timezone
from apps.cart.models import Cart

logger = logging.getLogger(__name__)

@shared_task
def cleanup_expired_guest_carts_task(days: int = 30):
    """
    Periodic maintenance job: Purges inactive guest carts older than N days.
    """
    cutoff_time = timezone.now() - timedelta(days=days)
    expired_carts = Cart.objects.filter(
        user__isnull=True,
        updated_at__lte=cutoff_time,
    )
    count = expired_carts.count()
    expired_carts.delete()
    logger.info(f"Purged {count} expired guest shopping carts.")
    return f"Purged {count} expired guest shopping carts."
