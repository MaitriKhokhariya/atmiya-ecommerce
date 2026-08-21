from decimal import Decimal
from typing import Dict, Any, List
from django.db.models import Sum, Count, Avg, Q
from django.utils import timezone
from datetime import timedelta

from apps.accounts.models import User
from apps.vendors.models import Vendor
from apps.catalog.models import Product, Category
from apps.orders.models import Order, SubOrder, OrderItem
from apps.reviews.models import Review

def get_platform_executive_kpis() -> Dict[str, Any]:
    """
    Returns executive platform-wide financial & operational KPIs for superadmin.
    """
    # 1. Financial aggregates
    suborder_stats = SubOrder.objects.aggregate(
        total_suborders=Count("id"),
        gross_gmv=Sum("total_amount", filter=~Q(status=SubOrder.SubOrderStatus.CANCELLED)),
        platform_commission=Sum("commission_amount", filter=~Q(status=SubOrder.SubOrderStatus.CANCELLED)),
        vendor_payouts=Sum("vendor_payout", filter=~Q(status=SubOrder.SubOrderStatus.CANCELLED)),
        delivered_orders=Count("id", filter=Q(status=SubOrder.SubOrderStatus.DELIVERED)),
        cancelled_orders=Count("id", filter=Q(status=SubOrder.SubOrderStatus.CANCELLED)),
    )

    # 2. Orders & User counts
    total_orders = Order.objects.count()
    total_customers = User.objects.filter(role=User.Role.CUSTOMER).count()
    total_vendors = Vendor.objects.filter(approval_status=Vendor.ApprovalStatus.APPROVED).count()
    pending_vendor_applications = Vendor.objects.filter(approval_status=Vendor.ApprovalStatus.PENDING).count()
    total_products = Product.objects.filter(is_active=True).count()
    total_reviews = Review.objects.filter(status=Review.ReviewStatus.APPROVED).count()

    return {
        "gross_gmv": suborder_stats["gross_gmv"] or Decimal("0.00"),
        "platform_commission": suborder_stats["platform_commission"] or Decimal("0.00"),
        "vendor_payouts": suborder_stats["vendor_payouts"] or Decimal("0.00"),
        "total_orders": total_orders,
        "total_suborders": suborder_stats["total_suborders"] or 0,
        "delivered_orders": suborder_stats["delivered_orders"] or 0,
        "cancelled_orders": suborder_stats["cancelled_orders"] or 0,
        "total_customers": total_customers,
        "total_vendors": total_vendors,
        "pending_vendor_applications": pending_vendor_applications,
        "total_products": total_products,
        "total_reviews": total_reviews,
    }


def get_vendor_leaderboard(limit: int = 10) -> List[Dict[str, Any]]:
    """
    Ranks approved marketplace vendors by total gross GMV and platform commission generated.
    """
    vendors = Vendor.objects.filter(approval_status=Vendor.ApprovalStatus.APPROVED).annotate(
        gmv=Sum("sub_orders__total_amount", filter=~Q(sub_orders__status=SubOrder.SubOrderStatus.CANCELLED)),
        commission=Sum("sub_orders__commission_amount", filter=~Q(sub_orders__status=SubOrder.SubOrderStatus.CANCELLED)),
        completed_orders=Count("sub_orders__id", filter=Q(sub_orders__status=SubOrder.SubOrderStatus.DELIVERED)),
    ).order_by("-gmv")[:limit]

    leaderboard = []
    for v in vendors:
        leaderboard.append({
            "id": v.id,
            "store_name": v.store_name,
            "slug": v.slug,
            "commission_percentage": v.commission_percentage,
            "gmv": v.gmv or Decimal("0.00"),
            "commission": v.commission or Decimal("0.00"),
            "completed_orders": v.completed_orders or 0,
            "total_products": v.products.count(),
        })
    return leaderboard


def get_category_revenue_distribution() -> List[Dict[str, Any]]:
    """
    Aggregates GMV generated per root product category.
    """
    categories = Category.objects.filter(parent__isnull=True).annotate(
        revenue=Sum("products__order_items__total_price", filter=~Q(products__order_items__sub_order__status=SubOrder.SubOrderStatus.CANCELLED)),
        units_sold=Sum("products__order_items__quantity", filter=~Q(products__order_items__sub_order__status=SubOrder.SubOrderStatus.CANCELLED)),
    ).order_by("-revenue")

    distribution = []
    for cat in categories:
        distribution.append({
            "name": cat.name,
            "slug": cat.slug,
            "revenue": cat.revenue or Decimal("0.00"),
            "units_sold": cat.units_sold or 0,
        })
    return distribution


def get_platform_sales_velocity(days: int = 7) -> List[Dict[str, Any]]:
    """
    Computes daily platform GMV and commission velocity for the last N days.
    """
    today = timezone.now().date()
    velocity = []

    for i in range(days - 1, -1, -1):
        target_date = today - timedelta(days=i)
        stats = SubOrder.objects.filter(
            created_at__date=target_date,
        ).exclude(status=SubOrder.SubOrderStatus.CANCELLED).aggregate(
            gmv=Sum("total_amount"),
            commission=Sum("commission_amount")
        )

        velocity.append({
            "date": target_date.strftime("%d %b"),
            "gmv": float(stats["gmv"] or Decimal("0.00")),
            "commission": float(stats["commission"] or Decimal("0.00")),
        })

    return velocity


def get_platform_order_status_distribution() -> Dict[str, int]:
    """
    Returns platform-wide order status breakdown.
    """
    counts = SubOrder.objects.values("status").annotate(count=Count("id"))
    dist_map = {item["status"]: item["count"] for item in counts}
    
    return {
        "CONFIRMED": dist_map.get("CONFIRMED", 0),
        "PROCESSING": dist_map.get("PROCESSING", 0),
        "SHIPPED": dist_map.get("SHIPPED", 0),
        "DELIVERED": dist_map.get("DELIVERED", 0),
        "CANCELLED": dist_map.get("CANCELLED", 0),
    }
