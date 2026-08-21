from decimal import Decimal
from typing import Optional
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.vendors.models import Vendor
from apps.catalog.models import Category
from apps.cart.models import Cart
from apps.promotions.models import Coupon, CouponUsage

@transaction.atomic
def create_coupon(
    *,
    code: str,
    title: str,
    discount_type: str,
    discount_value: Decimal,
    valid_from: timezone.datetime,
    valid_to: timezone.datetime,
    min_purchase_amount: Decimal = Decimal("0.00"),
    max_discount_amount: Optional[Decimal] = None,
    vendor: Optional[Vendor] = None,
    category: Optional[Category] = None,
    usage_limit_total: int = 1000,
    usage_limit_per_user: int = 1,
) -> Coupon:
    """
    Creates a new promotional coupon code with scope and limit validation.
    """
    if valid_to <= valid_from:
        raise ValidationError(_("Expiration date (valid_to) must be after start date (valid_from)."))

    if discount_value <= Decimal("0.00"):
        raise ValidationError(_("Discount value must be greater than zero."))

    if discount_type == Coupon.DiscountType.PERCENTAGE and discount_value > Decimal("100.00"):
        raise ValidationError(_("Percentage discount cannot exceed 100%."))

    return Coupon.objects.create(
        code=code,
        title=title,
        discount_type=discount_type,
        discount_value=discount_value,
        min_purchase_amount=min_purchase_amount,
        max_discount_amount=max_discount_amount,
        vendor=vendor,
        category=category,
        valid_from=valid_from,
        valid_to=valid_to,
        usage_limit_total=usage_limit_total,
        usage_limit_per_user=usage_limit_per_user,
    )


@transaction.atomic
def validate_and_apply_coupon_to_cart(
    *,
    cart: Cart,
    coupon_code: str,
    user: Optional[User] = None,
) -> Coupon:
    """
    Validates all rules for a coupon against the current shopping cart and user history,
    then attaches the coupon to the Cart model.
    """
    code_cleaned = coupon_code.strip().upper()
    try:
        coupon = Coupon.objects.get(code=code_cleaned)
    except Coupon.DoesNotExist:
        raise ValidationError(_("Invalid coupon code. Please check and try again."))

    if not coupon.is_active:
        raise ValidationError(_("This coupon is no longer active."))

    now = timezone.now()
    if now < coupon.valid_from:
        raise ValidationError(_("This coupon is not yet valid."))

    if now > coupon.valid_to:
        raise ValidationError(_("This coupon has expired."))

    if coupon.used_count >= coupon.usage_limit_total:
        raise ValidationError(_("This coupon has reached its total usage limit."))

    # Check user redemption limit if user is authenticated
    if user and user.is_authenticated:
        user_usages = CouponUsage.objects.filter(coupon=coupon, user=user).count()
        if user_usages >= coupon.usage_limit_per_user:
            raise ValidationError(
                _("You have already used this coupon {} time(s) (Maximum limit: {}).").format(
                    user_usages, coupon.usage_limit_per_user
                )
            )

    # Check cart items eligibility
    eligible_items_total = Decimal("0.00")
    for item in cart.items.all():
        if coupon.vendor and item.product.vendor != coupon.vendor:
            continue
        if coupon.category and item.product.category != coupon.category:
            continue
        eligible_items_total += item.total_price

    if eligible_items_total == Decimal("0.00"):
        if coupon.vendor:
            raise ValidationError(_("This coupon is only valid for items sold by {}.").format(coupon.vendor.store_name))
        if coupon.category:
            raise ValidationError(_("This coupon is only valid for items in category '{}'.").format(coupon.category.name))
        raise ValidationError(_("No items in your cart qualify for this coupon."))

    if eligible_items_total < coupon.min_purchase_amount:
        raise ValidationError(
            _("Minimum purchase of ₹{} required for this coupon. Eligible items total: ₹{}").format(
                coupon.min_purchase_amount, eligible_items_total
            )
        )

    # Apply to cart
    cart.coupon = coupon
    cart.save(update_fields=["coupon", "updated_at"])
    return coupon


@transaction.atomic
def remove_coupon_from_cart(*, cart: Cart) -> None:
    """
    Removes the attached coupon from the shopping cart.
    """
    cart.coupon = None
    cart.save(update_fields=["coupon", "updated_at"])


@transaction.atomic
def record_coupon_redemption(
    *,
    coupon: Coupon,
    user: User,
    order_reference: str,
    discount_amount: Decimal,
) -> CouponUsage:
    """
    Permanently records the successful redemption of a coupon during checkout confirmation.
    """
    usage = CouponUsage.objects.create(
        coupon=coupon,
        user=user,
        order_reference=order_reference,
        discount_amount=discount_amount,
    )
    coupon.used_count += 1
    coupon.save(update_fields=["used_count", "updated_at"])
    return usage
