import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimeStampedModel

def generate_order_number() -> str:
    """Generates unique human-readable order number e.g. ATM-20260820-A1B2C3"""
    from django.utils import timezone
    date_str = timezone.now().strftime("%Y%m%d")
    unique_suffix = uuid.uuid4().hex[:6].upper()
    return f"ATM-{date_str}-{unique_suffix}"

class Order(TimeStampedModel):
    """
    Parent customer order encapsulating total financial invoice, shipping address,
    payment status, and routing to one or more vendor-specific sub-orders.
    """
    class OrderStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending Confirmation")
        CONFIRMED = "CONFIRMED", _("Confirmed & In Queue")
        PROCESSING = "PROCESSING", _("Processing by Vendors")
        PARTIALLY_SHIPPED = "PARTIALLY_SHIPPED", _("Partially Shipped")
        SHIPPED = "SHIPPED", _("All Items Shipped")
        DELIVERED = "DELIVERED", _("Delivered")
        CANCELLED = "CANCELLED", _("Cancelled")
        REFUNDED = "REFUNDED", _("Refunded")

    class PaymentStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending Payment")
        AUTHORIZED = "AUTHORIZED", _("Payment Authorized")
        PAID = "PAID", _("Paid Successfully")
        FAILED = "FAILED", _("Payment Failed")
        REFUNDED = "REFUNDED", _("Refunded")

    class PaymentMethod(models.TextChoices):
        COD = "COD", _("Cash on Delivery (COD)")
        RAZORPAY = "RAZORPAY", _("Razorpay (UPI / NetBanking / Cards)")
        STRIPE = "STRIPE", _("Stripe (Credit / Debit Cards)")
        WALLET = "WALLET", _("Atmiya Pay Wallet")

    order_number = models.CharField(
        max_length=32,
        unique=True,
        default=generate_order_number,
        db_index=True,
        editable=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders"
    )
    status = models.CharField(
        max_length=25,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING,
        db_index=True
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.COD
    )
    
    # Financial breakdown
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, help_text=_("Catalog M.R.P. subtotal"))
    discount_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"), help_text=_("Catalog discounts"))
    coupon_discount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"), help_text=_("Voucher discount"))
    tax_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"), help_text=_("Total GST tax"))
    shipping_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"), help_text=_("Delivery fee"))
    grand_total = models.DecimalField(max_digits=12, decimal_places=2, help_text=_("Final customer payable amount"))

    # Shipping Address Snapshot (Immutable against user address profile edits)
    shipping_full_name = models.CharField(max_length=150)
    shipping_phone = models.CharField(max_length=20)
    shipping_street_address = models.CharField(max_length=255)
    shipping_apartment = models.CharField(max_length=255, blank=True)
    shipping_city = models.CharField(max_length=100)
    shipping_state = models.CharField(max_length=100)
    shipping_postal_code = models.CharField(max_length=20)
    shipping_country = models.CharField(max_length=100, default="India")

    applied_coupon_code = models.CharField(max_length=30, blank=True)
    customer_notes = models.TextField(blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Order")
        verbose_name_plural = _("Orders")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"Order {self.order_number} - {self.user.email} (₹{self.grand_total})"

    @property
    def total_items_count(self) -> int:
        return sum(sub.items_count for sub in self.sub_orders.all())


class SubOrder(TimeStampedModel):
    """
    Vendor-specific child order automatically split from the parent order.
    Each vendor fulfills, packs, generates invoices, and ships their own sub-orders.
    """
    class SubOrderStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending Acceptance")
        CONFIRMED = "CONFIRMED", _("Order Confirmed")
        PROCESSING = "PROCESSING", _("Packing & Processing")
        SHIPPED = "SHIPPED", _("Dispatched / Shipped")
        DELIVERED = "DELIVERED", _("Delivered to Customer")
        CANCELLED = "CANCELLED", _("Cancelled")
        RETURNED = "RETURNED", _("Returned")

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="sub_orders"
    )
    vendor = models.ForeignKey(
        "vendors.Vendor",
        on_delete=models.PROTECT,
        related_name="sub_orders"
    )
    sub_order_number = models.CharField(
        max_length=40,
        unique=True,
        db_index=True,
        editable=False
    )
    status = models.CharField(
        max_length=20,
        choices=SubOrderStatus.choices,
        default=SubOrderStatus.PENDING,
        db_index=True
    )

    # Vendor financial share
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    shipping_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Marketplace economics
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, help_text=_("Platform commission percentage"))
    commission_amount = models.DecimalField(max_digits=12, decimal_places=2, help_text=_("Platform fee deducted from total"))
    vendor_payout = models.DecimalField(max_digits=12, decimal_places=2, help_text=_("Net payout credited to vendor"))

    # Shipping Logistics
    courier_partner = models.CharField(max_length=100, blank=True, help_text=_("e.g. BlueDart, Delhivery, DTDC"))
    tracking_number = models.CharField(max_length=100, blank=True, db_index=True)
    tracking_url = models.URLField(blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = _("Vendor Sub-Order")
        verbose_name_plural = _("Vendor Sub-Orders")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["vendor", "status"]),
        ]

    def __str__(self):
        return f"{self.sub_order_number} ({self.vendor.store_name}) - ₹{self.total_amount}"

    @property
    def items_count(self) -> int:
        return sum(item.quantity for item in self.items.all())


class OrderItem(models.Model):
    """
    Immutable line item snapshot of a purchased product inside a vendor sub-order.
    """
    sub_order = models.ForeignKey(
        SubOrder,
        on_delete=models.CASCADE,
        related_name="items"
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.PROTECT,
        related_name="order_items"
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items"
    )
    product_name = models.CharField(max_length=255)
    variant_name = models.CharField(max_length=255, blank=True)
    sku = models.CharField(max_length=100)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("18.00"))
    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = _("Order Item")
        verbose_name_plural = _("Order Items")

    def __str__(self):
        return f"{self.quantity}x {self.product_name} ({self.sku})"


class OrderStatusHistory(models.Model):
    """
    Audit log of status updates across order fulfillment lifecycles.
    """
    sub_order = models.ForeignKey(
        SubOrder,
        on_delete=models.CASCADE,
        related_name="status_history"
    )
    status = models.CharField(max_length=30)
    notes = models.TextField(blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("Order Status History")
        verbose_name_plural = _("Order Status History")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.sub_order.sub_order_number} -> {self.status} on {self.created_at:%Y-%m-%d %H:%M}"
