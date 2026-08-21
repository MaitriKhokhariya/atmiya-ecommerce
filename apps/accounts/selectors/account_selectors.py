from typing import Optional
from django.db.models import QuerySet
from apps.accounts.models import User, Address

def get_user_addresses(user: User) -> QuerySet[Address]:
    """
    Returns all addresses for a user ordered with default addresses first.
    """
    return Address.objects.filter(user=user).order_by("-is_default", "-created_at")

def get_default_shipping_address(user: User) -> Optional[Address]:
    """
    Retrieves the primary shipping address for the given user.
    """
    return Address.objects.filter(
        user=user,
        address_type=Address.AddressType.SHIPPING,
        is_default=True
    ).first()

def get_default_billing_address(user: User) -> Optional[Address]:
    """
    Retrieves the primary billing address for the given user.
    """
    return Address.objects.filter(
        user=user,
        address_type=Address.AddressType.BILLING,
        is_default=True
    ).first()

def get_user_by_email(email: str) -> Optional[User]:
    """
    Safely retrieves a user by their unique email (case-insensitive).
    """
    return User.objects.filter(email__iexact=email.strip()).first()
