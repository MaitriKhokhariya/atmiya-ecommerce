from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from apps.accounts.models import User
from apps.vendors.models import Vendor

@transaction.atomic
def apply_for_vendor(
    *,
    user: User,
    store_name: str,
    description: str,
    support_email: str,
    support_phone: str = "",
    business_address: str,
    tax_number: str = "",
    logo=None,
    banner=None,
) -> Vendor:
    """
    Submits an onboarding application for a vendor storefront.
    Upgrades user role to VENDOR if they are currently a CUSTOMER.
    """
    if hasattr(user, "vendor_profile"):
        raise ValidationError(_("You have already submitted a vendor storefront application."))

    if Vendor.objects.filter(store_name__iexact=store_name.strip()).exists():
        raise ValidationError({"store_name": _("A storefront with this name already exists. Please choose a distinct store name.")})

    # Upgrade user role
    if user.role != User.Role.VENDOR and user.role != User.Role.ADMIN:
        user.role = User.Role.VENDOR
        user.save(update_fields=["role"])

    vendor = Vendor.objects.create(
        user=user,
        store_name=store_name.strip(),
        description=description.strip(),
        support_email=support_email.strip(),
        support_phone=support_phone.strip(),
        business_address=business_address.strip(),
        tax_number=tax_number.strip(),
        logo=logo,
        banner=banner,
        approval_status=Vendor.ApprovalStatus.PENDING,
        business_status=Vendor.BusinessStatus.ACTIVE,
    )
    return vendor


@transaction.atomic
def update_vendor_profile(
    *,
    vendor: Vendor,
    description: str,
    support_email: str,
    support_phone: str = "",
    business_address: str,
    tax_number: str = "",
    logo=None,
    banner=None,
) -> Vendor:
    """
    Updates operational details of an existing vendor profile.
    """
    vendor.description = description.strip()
    vendor.support_email = support_email.strip()
    vendor.support_phone = support_phone.strip()
    vendor.business_address = business_address.strip()
    vendor.tax_number = tax_number.strip()
    
    if logo is not None:
        vendor.logo = logo
    if banner is not None:
        vendor.banner = banner

    vendor.save()
    return vendor


@transaction.atomic
def approve_vendor(*, vendor: Vendor) -> Vendor:
    """
    Admin action to approve a pending vendor application.
    """
    vendor.approval_status = Vendor.ApprovalStatus.APPROVED
    vendor.business_status = Vendor.BusinessStatus.ACTIVE
    vendor.approved_at = timezone.now()
    vendor.rejection_reason = ""
    vendor.save(update_fields=["approval_status", "business_status", "approved_at", "rejection_reason", "updated_at"])
    return vendor


@transaction.atomic
def reject_vendor(*, vendor: Vendor, reason: str) -> Vendor:
    """
    Admin action to reject a vendor application with feedback.
    """
    vendor.approval_status = Vendor.ApprovalStatus.REJECTED
    vendor.rejection_reason = reason.strip()
    vendor.save(update_fields=["approval_status", "rejection_reason", "updated_at"])
    return vendor


@transaction.atomic
def suspend_vendor(*, vendor: Vendor, reason: str = "") -> Vendor:
    """
    Suspends a vendor due to policy violations or seller requests.
    """
    vendor.business_status = Vendor.BusinessStatus.SUSPENDED
    if reason:
        vendor.rejection_reason = reason.strip()
    vendor.save(update_fields=["business_status", "rejection_reason", "updated_at"])
    return vendor


@transaction.atomic
def reactivate_vendor(*, vendor: Vendor) -> Vendor:
    """
    Reactivates a suspended or inactive vendor.
    """
    vendor.business_status = Vendor.BusinessStatus.ACTIVE
    vendor.save(update_fields=["business_status", "updated_at"])
    return vendor
