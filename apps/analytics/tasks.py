import logging
from celery import shared_task
from apps.analytics.selectors import get_platform_executive_kpis

logger = logging.getLogger(__name__)

@shared_task
def generate_daily_vendor_payout_summaries_task():
    """
    Nightly periodic job: Aggregates daily marketplace GMV, commission metrics, and logs snapshot.
    """
    kpis = get_platform_executive_kpis()
    logger.info(
        f"[Nightly Summary] Total GMV: ₹{kpis['gross_gmv']} | "
        f"Platform Revenue: ₹{kpis['platform_commission']} | "
        f"Delivered Orders: {kpis['delivered_orders']}"
    )
    return kpis
