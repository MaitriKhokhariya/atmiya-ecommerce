from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimeStampedModel

class Inventory(TimeStampedModel):
    """
    Tracks real-time stock levels with reservation and sold counters.
    Guarded by database-level row locks (select_for_update) to prevent overselling race conditions.
    """
    vendor = models.ForeignKey(
        "vendors.Vendor",
        on_delete=models.CASCADE,
        related_name="inventories",
        help_text=_("The vendor owning this inventory.")
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="inventory_records",
        help_text=_("The parent catalog product.")
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="inventory_records",
        help_text=_("Specific product variant (if applicable).")
    )
    sku = models.CharField(
        max_length=100,
        db_index=True,
        help_text=_("SKU identifier matching product or variant.")
    )
    quantity_available = models.PositiveIntegerField(
        default=0,
        help_text=_("Available quantity ready for sale.")
    )
    quantity_reserved = models.PositiveIntegerField(
        default=0,
        help_text=_("Quantity locked in active pending checkout sessions.")
    )
    quantity_sold = models.PositiveIntegerField(
        default=0,
        help_text=_("Cumulative quantity completed and fulfilled.")
    )
    low_stock_threshold = models.PositiveIntegerField(
        default=5,
        help_text=_("Threshold under which low stock alerts are triggered.")
    )

    class Meta:
        verbose_name = _("Inventory Record")
        verbose_name_plural = _("Inventory Records")
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "variant"],
                name="unique_inventory_per_product_or_variant"
            )
        ]
        indexes = [
            models.Index(fields=["sku"]),
            models.Index(fields=["vendor", "quantity_available"]),
        ]

    def __str__(self):
        item_name = self.variant.name if self.variant else self.product.name
        return f"{item_name} (SKU: {self.sku}) - Avail: {self.quantity_available} | Res: {self.quantity_reserved}"

    @property
    def total_stock(self) -> int:
        """Physical inventory currently on hand in warehouse."""
        return self.quantity_available + self.quantity_reserved

    @property
    def is_low_stock(self) -> bool:
        """True if available stock is at or below the configured low stock threshold."""
        return 0 < self.quantity_available <= self.low_stock_threshold

    @property
    def is_out_of_stock(self) -> bool:
        """True if no units are available for purchase."""
        return self.quantity_available <= 0


class StockTransaction(models.Model):
    """
    Immutable audit ledger tracking every single stock movement across the platform.
    """
    class TransactionType(models.TextChoices):
        STOCK_IN = "STOCK_IN", _("Stock In (Restock / Inward)")
        RESERVED = "RESERVED", _("Stock Reserved (Checkout Initiated)")
        RELEASED = "RELEASED", _("Stock Released (Checkout Cancelled / Expired)")
        SOLD = "SOLD", _("Stock Deducted (Order Paid & Confirmed)")
        ADJUSTMENT = "ADJUSTMENT", _("Manual Audit Adjustment")
        RETURNED = "RETURNED", _("Customer Return (Restocked)")

    inventory = models.ForeignKey(
        Inventory,
        on_delete=models.CASCADE,
        related_name="transactions"
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TransactionType.choices,
        db_index=True
    )
    quantity = models.IntegerField(
        help_text=_("Delta quantity (+ for inward/returns/release, - for reserve/sold/deduct).")
    )
    reference_id = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text=_("Associated Order Number, Session ID, or Inward Batch Reference.")
    )
    balance_after = models.PositiveIntegerField(
        help_text=_("Available quantity remaining after this transaction was processed.")
    )
    notes = models.TextField(
        blank=True,
        help_text=_("Audit reasoning or notes.")
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("Stock Transaction")
        verbose_name_plural = _("Stock Transactions")
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.get_transaction_type_display()}] {self.quantity:+d} units -> Bal: {self.balance_after} ({self.created_at:%Y-%m-%d %H:%M})"
