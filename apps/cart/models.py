from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimeStampedModel

class Cart(TimeStampedModel):
    """
    Persistent shopping cart supporting both authenticated users and anonymous guest sessions.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="carts",
        help_text=_("The user who owns this cart (if authenticated).")
    )
    session_key = models.CharField(
        max_length=40,
        null=True,
        blank=True,
        db_index=True,
        help_text=_("Session key for unauthenticated guest carts.")
    )
    coupon = models.ForeignKey(
        "promotions.Coupon",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="carts",
        help_text=_("Applied promotional coupon code.")
    )

    class Meta:
        verbose_name = _("Shopping Cart")
        verbose_name_plural = _("Shopping Carts")
        ordering = ["-updated_at"]

    def __str__(self):
        owner = self.user.email if self.user else f"Guest ({self.session_key})"
        return f"Cart #{self.id} for {owner}"

    @property
    def total_items_count(self) -> int:
        """Total number of individual item units in the cart."""
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self) -> Decimal:
        """Sum of regular base (M.R.P.) prices across all items."""
        total = Decimal("0.00")
        for item in self.items.all():
            base_p = item.variant.price if item.variant else item.product.base_price
            total += base_p * item.quantity
        return total

    @property
    def discount_total(self) -> Decimal:
        """Total savings / discounts applied across all items."""
        total = Decimal("0.00")
        for item in self.items.all():
            total += item.savings
        return total

    @property
    def items_total(self) -> Decimal:
        """Total of effective selling prices (subtotal - discount)."""
        return sum(item.total_price for item in self.items.all())

    @property
    def coupon_discount(self) -> Decimal:
        """Calculates discount granted by the currently applied coupon."""
        if not self.coupon or not self.coupon.is_valid_now:
            return Decimal("0.00")

        # Determine eligible items
        eligible_items_total = Decimal("0.00")
        for item in self.items.all():
            if self.coupon.vendor and item.product.vendor != self.coupon.vendor:
                continue
            if self.coupon.category and item.product.category != self.coupon.category:
                continue
            eligible_items_total += item.total_price

        if eligible_items_total < self.coupon.min_purchase_amount:
            return Decimal("0.00")

        if self.coupon.discount_type == self.coupon.DiscountType.PERCENTAGE:
            discount = (eligible_items_total * (self.coupon.discount_value / Decimal("100.00"))).quantize(Decimal("0.01"))
            if self.coupon.max_discount_amount:
                discount = min(discount, self.coupon.max_discount_amount)
            return discount
        elif self.coupon.discount_type == self.coupon.DiscountType.FLAT:
            return min(self.coupon.discount_value, eligible_items_total)

        return Decimal("0.00")

    @property
    def tax_total(self) -> Decimal:
        """Estimated GST tax (computed per product tax percentage)."""
        total = Decimal("0.00")
        for item in self.items.all():
            tax_rate = item.product.tax_percentage / Decimal("100.00")
            item_effective_total = item.unit_price * item.quantity
            total += (item_effective_total * tax_rate).quantize(Decimal("0.01"))
        return total

    @property
    def shipping_total(self) -> Decimal:
        """Free shipping for orders over ₹499, otherwise flat ₹50."""
        after_coupon_total = max(Decimal("0.00"), self.items_total - self.coupon_discount)
        if after_coupon_total >= Decimal("499.00") or after_coupon_total == Decimal("0.00"):
            return Decimal("0.00")
        return Decimal("50.00")

    @property
    def grand_total(self) -> Decimal:
        """Final payable amount (selling price - coupon discount + tax + shipping)."""
        after_coupon_total = max(Decimal("0.00"), self.items_total - self.coupon_discount)
        return after_coupon_total + self.shipping_total


class CartItem(TimeStampedModel):
    """
    Individual product or variant line item inside a cart.
    """
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items"
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="cart_items"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="cart_items"
    )
    quantity = models.PositiveIntegerField(
        default=1,
        help_text=_("Quantity of units added to cart.")
    )

    class Meta:
        verbose_name = _("Cart Item")
        verbose_name_plural = _("Cart Items")
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product", "variant"],
                name="unique_cart_item"
            )
        ]

    def __str__(self):
        title = self.variant.name if self.variant else self.product.name
        return f"{self.quantity}x {title} in Cart #{self.cart_id}"

    @property
    def unit_price(self) -> Decimal:
        """Effective selling unit price for this product/variant."""
        if self.variant:
            return self.variant.effective_price
        return self.product.effective_price

    @property
    def base_price(self) -> Decimal:
        """Base M.R.P. price."""
        if self.variant:
            return self.variant.price
        return self.product.base_price

    @property
    def total_price(self) -> Decimal:
        """Effective unit price * quantity."""
        return self.unit_price * self.quantity

    @property
    def savings(self) -> Decimal:
        """Difference between base price and effective price * quantity."""
        if self.base_price > self.unit_price:
            return (self.base_price - self.unit_price) * self.quantity
        return Decimal("0.00")
