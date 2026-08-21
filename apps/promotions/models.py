from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimeStampedModel

class Coupon(TimeStampedModel):
    """
    Promotional coupon with support for percentage, flat discounts, platform-wide,
    vendor-scoped, category-scoped, and per-user usage limits.
    """
    class DiscountType(models.TextChoices):
        PERCENTAGE = "PERCENTAGE", _("Percentage (%)")
        FLAT = "FLAT", _("Flat Fixed Amount (₹)")

    code = models.CharField(
        max_length=30,
        unique=True,
        db_index=True,
        help_text=_("Unique coupon code uppercase (e.g. ATMIYA20, WELCOME100).")
    )
    title = models.CharField(
        max_length=150,
        help_text=_("Promotional banner title or description.")
    )
    discount_type = models.CharField(
        max_length=20,
        choices=DiscountType.choices,
        default=DiscountType.PERCENTAGE
    )
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text=_("Percentage (e.g. 15.00 for 15%) or Fixed Amount (e.g. 250.00 for ₹250).")
    )
    min_purchase_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text=_("Minimum cart/item value required to apply coupon.")
    )
    max_discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Maximum discount cap for percentage-based coupons.")
    )
    vendor = models.ForeignKey(
        "vendors.Vendor",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="coupons",
        help_text=_("Vendor scope. Leave blank for platform-wide coupons.")
    )
    category = models.ForeignKey(
        "catalog.Category",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="coupons",
        help_text=_("Category scope. Leave blank for all categories.")
    )
    valid_from = models.DateTimeField(
        default=timezone.now,
        help_text=_("Start date and time of validity.")
    )
    valid_to = models.DateTimeField(
        help_text=_("Expiration date and time of validity.")
    )
    usage_limit_total = models.PositiveIntegerField(
        default=1000,
        help_text=_("Total number of times this coupon can be redeemed across the platform.")
    )
    usage_limit_per_user = models.PositiveIntegerField(
        default=1,
        help_text=_("Maximum number of times a single customer can redeem this coupon.")
    )
    used_count = models.PositiveIntegerField(
        default=0,
        help_text=_("Counter tracking total successful redemptions.")
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_("Master toggle switch to enable/disable coupon.")
    )

    class Meta:
        verbose_name = _("Coupon")
        verbose_name_plural = _("Coupons")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["code", "is_active"]),
            models.Index(fields=["valid_from", "valid_to"]),
        ]

    def __str__(self):
        scope = self.vendor.store_name if self.vendor else ("Category: " + self.category.name if self.category else "Platform-Wide")
        return f"{self.code} ({self.get_discount_type_display()}: {self.discount_value}) - {scope}"

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    @property
    def is_valid_now(self) -> bool:
        """Checks if coupon is currently active, within date range, and has remaining usage."""
        now = timezone.now()
        return (
            self.is_active
            and self.valid_from <= now <= self.valid_to
            and self.used_count < self.usage_limit_total
        )

    @property
    def is_expired(self) -> bool:
        """True if current time has passed valid_to date."""
        return timezone.now() > self.valid_to

    @property
    def is_usage_exhausted(self) -> bool:
        """True if coupon has hit platform-wide redemption limit."""
        return self.used_count >= self.usage_limit_total


class CouponUsage(models.Model):
    """
    Audit log tracking each customer redemption of a promotional coupon.
    """
    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.CASCADE,
        related_name="usages"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="coupon_usages"
    )
    order_reference = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text=_("Associated order ID or reference.")
    )
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text=_("Actual discount value credited in this redemption.")
    )
    used_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("Coupon Usage")
        verbose_name_plural = _("Coupon Usages")
        ordering = ["-used_at"]

    def __str__(self):
        return f"{self.user.email} used {self.coupon.code} (-₹{self.discount_amount}) on {self.used_at:%Y-%m-%d}"
