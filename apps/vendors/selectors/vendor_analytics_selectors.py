from decimal import Decimal
from typing import Dict, Any, List
from django.db.models import Sum, Count, Avg, Q
from django.utils import timezone
from datetime import timedelta

from apps.vendors.models import Vendor
from apps.catalog.models import Product
from apps.orders.models import SubOrder
from apps.reviews.models import Review

def get_vendor_dashboard_metrics(vendor: Vendor) -> Dict[str, Any]:
    """
    Computes all financial, operational, inventory, and customer satisfaction KPIs for the vendor.
    """
    # 1. Orders & Financials (Exclude Cancelled)
    order_stats = SubOrder.objects.filter(vendor=vendor).aggregate(
        total_orders=Count("id"),
        gross_sales=Sum("total_amount", filter=~Q(status=SubOrder.SubOrderStatus.CANCELLED)),
        net_payout=Sum("vendor_payout", filter=~Q(status=SubOrder.SubOrderStatus.CANCELLED)),
        commission_paid=Sum("commission_amount", filter=~Q(status=SubOrder.SubOrderStatus.CANCELLED)),
        pending_orders=Count("id", filter=Q(status__in=[SubOrder.SubOrderStatus.CONFIRMED, SubOrder.SubOrderStatus.PROCESSING])),
        completed_orders=Count("id", filter=Q(status=SubOrder.SubOrderStatus.DELIVERED)),
    )

    # 2. Product & Inventory Health
    products_qs = Product.objects.filter(vendor=vendor)
    total_products = products_qs.count()
    low_stock = products_qs.filter(stock__gt=0, stock__lte=5).count()
    out_of_stock = products_qs.filter(stock=0).count()

    # 3. Storefront Reviews & Rating
    review_stats = Review.objects.filter(product__vendor=vendor, status=Review.ReviewStatus.APPROVED).aggregate(
        avg_rating=Avg("rating"),
        total_reviews=Count("id")
    )

    return {
        "gross_sales": order_stats["gross_sales"] or Decimal("0.00"),
        "net_payout": order_stats["net_payout"] or Decimal("0.00"),
        "commission_paid": order_stats["commission_paid"] or Decimal("0.00"),
        "total_orders": order_stats["total_orders"] or 0,
        "pending_orders": order_stats["pending_orders"] or 0,
        "completed_orders": order_stats["completed_orders"] or 0,
        "total_products": total_products,
        "low_stock_count": low_stock,
        "out_of_stock_count": out_of_stock,
        "avg_rating": round(review_stats["avg_rating"] or 0.0, 2),
        "total_reviews": review_stats["total_reviews"] or 0,
    }


def get_vendor_top_products(vendor: Vendor, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Returns top performing products for the vendor sorted by total sales / units.
    """
    return Product.objects.filter(vendor=vendor).order_by("-total_reviews", "-average_rating")[:limit]


def get_vendor_order_status_distribution(vendor: Vendor) -> Dict[str, int]:
    """
    Returns count of sub-orders per status.
    """
    counts = SubOrder.objects.filter(vendor=vendor).values("status").annotate(count=Count("id"))
    dist_map = {item["status"]: item["count"] for item in counts}
    
    return {
        "CONFIRMED": dist_map.get("CONFIRMED", 0),
        "PROCESSING": dist_map.get("PROCESSING", 0),
        "SHIPPED": dist_map.get("SHIPPED", 0),
        "DELIVERED": dist_map.get("DELIVERED", 0),
        "CANCELLED": dist_map.get("CANCELLED", 0),
    }


def get_vendor_recent_sales_trend(vendor: Vendor, days: int = 7) -> List[Dict[str, Any]]:
    """
    Returns sales revenue grouped by day for the last N days.
    """
    today = timezone.now().date()
    trend = []

    for i in range(days - 1, -1, -1):
        target_date = today - timedelta(days=i)
        daily_total = SubOrder.objects.filter(
            vendor=vendor,
            created_at__date=target_date,
        ).exclude(status=SubOrder.SubOrderStatus.CANCELLED).aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00")

        trend.append({
            "date": target_date.strftime("%d %b"),
            "amount": float(daily_total),
        })

    return trend
