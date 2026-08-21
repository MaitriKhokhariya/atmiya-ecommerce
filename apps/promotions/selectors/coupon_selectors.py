from typing import Optional
from django.db.models import QuerySet, F
from django.utils import timezone
from apps.accounts.models import User
from apps.vendors.models import Vendor
from apps.promotions.models import Coupon, CouponUsage

def get_active_coupons() -> QuerySet[Coupon]:
    """
    Returns all coupons currently available for customers.
    """
    now = timezone.now()
    return Coupon.objects.filter(
        is_active=True,
        valid_from__lte=now,
        valid_to__gte=now,
        used_count__lt=F("usage_limit_total")
    ).select_related("vendor", "category").order_by("-created_at")


def get_coupon_by_code(code: str) -> Optional[Coupon]:
    """
    Finds coupon by code.
    """
    return Coupon.objects.select_related("vendor", "category").filter(code=code.strip().upper()).first()


def get_coupons_for_vendor(vendor: Vendor) -> QuerySet[Coupon]:
    """
    Returns coupons created by or scoped to a specific vendor.
    """
    return Coupon.objects.filter(vendor=vendor).order_by("-created_at")


def get_user_coupon_usages(user: User) -> QuerySet[CouponUsage]:
    """
    Returns the redemption history for a specific customer.
    """
    return CouponUsage.objects.filter(user=user).select_related("coupon").order_by("-used_at")
