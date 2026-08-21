from typing import Optional
from django.db.models import QuerySet
from apps.accounts.models import User
from apps.vendors.models import Vendor

def get_vendor_by_user(user: User) -> Optional[Vendor]:
    """
    Retrieves the vendor profile belonging to a user, or None.
    Uses select_related for optimized single-query retrieval.
    """
    if not user.is_authenticated:
        return None
    return Vendor.objects.select_related("user").filter(user=user).first()


def get_vendor_by_slug(slug: str) -> Optional[Vendor]:
    """
    Finds an approved, active vendor storefront by slug.
    """
    return Vendor.objects.select_related("user").filter(
        slug=slug.strip(),
        approval_status=Vendor.ApprovalStatus.APPROVED,
        business_status=Vendor.BusinessStatus.ACTIVE,
    ).first()


def get_approved_vendors() -> QuerySet[Vendor]:
    """
    Returns all active and approved marketplace vendors for customer browsing.
    """
    return Vendor.objects.filter(
        approval_status=Vendor.ApprovalStatus.APPROVED,
        business_status=Vendor.BusinessStatus.ACTIVE,
    ).order_by("-approved_at", "store_name")


def get_pending_vendors() -> QuerySet[Vendor]:
    """
    Returns pending vendor applications awaiting admin review.
    """
    return Vendor.objects.select_related("user").filter(
        approval_status=Vendor.ApprovalStatus.PENDING
    ).order_by("created_at")


def get_all_vendors() -> QuerySet[Vendor]:
    """
    Returns all vendor accounts across all statuses.
    """
    return Vendor.objects.select_related("user").all().order_by("-created_at")
