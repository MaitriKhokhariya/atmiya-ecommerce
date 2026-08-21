from typing import Optional
from django.db.models import QuerySet
from apps.accounts.models import User
from apps.vendors.models import Vendor
from apps.orders.models import Order, SubOrder

def get_user_orders(user: User) -> QuerySet[Order]:
    """
    Returns all orders placed by the user with prefetched sub-orders, items, and vendors.
    """
    return Order.objects.filter(user=user).prefetch_related(
        "sub_orders__vendor",
        "sub_orders__items__product__images",
        "sub_orders__items__variant"
    ).order_by("-created_at")


def get_order_by_number(order_number: str, user: Optional[User] = None) -> Optional[Order]:
    """
    Finds order by order_number, optionally scoped to a user.
    """
    qs = Order.objects.prefetch_related(
        "sub_orders__vendor",
        "sub_orders__items__product__images",
        "sub_orders__status_history"
    ).filter(order_number=order_number.strip())
    if user and not user.is_staff:
        qs = qs.filter(user=user)
    return qs.first()


def get_vendor_suborders(vendor: Vendor, status: Optional[str] = None) -> QuerySet[SubOrder]:
    """
    Returns all sub-orders routed to a specific vendor.
    """
    qs = SubOrder.objects.filter(vendor=vendor).select_related(
        "order__user"
    ).prefetch_related(
        "items__product__images",
        "status_history"
    ).order_by("-created_at")
    if status:
        qs = qs.filter(status=status)
    return qs


def get_suborder_by_number(sub_order_number: str, vendor: Optional[Vendor] = None) -> Optional[SubOrder]:
    """
    Finds a vendor sub-order by sub_order_number.
    """
    qs = SubOrder.objects.select_related("order__user", "vendor").prefetch_related(
        "items__product__images",
        "status_history"
    ).filter(sub_order_number=sub_order_number.strip())
    if vendor:
        qs = qs.filter(vendor=vendor)
    return qs.first()
