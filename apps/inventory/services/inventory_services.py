from typing import Optional
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.vendors.models import Vendor
from apps.catalog.models import Product, ProductVariant
from apps.inventory.models import Inventory, StockTransaction

@transaction.atomic
def initialize_or_update_inventory(
    *,
    product: Product,
    variant: Optional[ProductVariant] = None,
    quantity_available: int,
    low_stock_threshold: int = 5,
) -> Inventory:
    """
    Initializes or updates the baseline stock level for a product or variant.
    """
    sku = variant.sku if variant else product.sku
    vendor = product.vendor

    inventory, created = Inventory.objects.select_for_update().get_or_create(
        product=product,
        variant=variant,
        defaults={
            "vendor": vendor,
            "sku": sku,
            "quantity_available": quantity_available,
            "low_stock_threshold": low_stock_threshold,
        }
    )

    if not created:
        delta = quantity_available - inventory.quantity_available
        inventory.quantity_available = quantity_available
        inventory.low_stock_threshold = low_stock_threshold
        inventory.save()

        if delta != 0:
            StockTransaction.objects.create(
                inventory=inventory,
                transaction_type=StockTransaction.TransactionType.ADJUSTMENT,
                quantity=delta,
                balance_after=inventory.quantity_available,
                notes="Manual inventory level update",
            )
    else:
        StockTransaction.objects.create(
            inventory=inventory,
            transaction_type=StockTransaction.TransactionType.STOCK_IN,
            quantity=quantity_available,
            balance_after=inventory.quantity_available,
            notes="Initial stock intake",
        )

    # Sync catalog stock
    if variant:
        variant.stock = quantity_available
        variant.save(update_fields=["stock", "updated_at"])
    else:
        product.stock = quantity_available
        product.save(update_fields=["stock", "updated_at"])

    return inventory


@transaction.atomic
def reserve_stock(
    *,
    inventory_id: int,
    quantity: int,
    reference_id: str = "",
) -> Inventory:
    """
    Locks the inventory row using `select_for_update()` and reserves stock for checkout.
    Guarantees that two concurrent checkouts cannot reserve the same physical units.
    """
    if quantity <= 0:
        raise ValidationError(_("Reservation quantity must be greater than zero."))

    inventory = Inventory.objects.select_for_update().get(id=inventory_id)

    if inventory.quantity_available < quantity:
        raise ValidationError(
            _("Insufficient stock available for SKU {}. Requested: {}, Available: {}").format(
                inventory.sku, quantity, inventory.quantity_available
            )
        )

    inventory.quantity_available -= quantity
    inventory.quantity_reserved += quantity
    inventory.save(update_fields=["quantity_available", "quantity_reserved", "updated_at"])

    StockTransaction.objects.create(
        inventory=inventory,
        transaction_type=StockTransaction.TransactionType.RESERVED,
        quantity=-quantity,
        reference_id=reference_id,
        balance_after=inventory.quantity_available,
        notes=f"Stock reserved for checkout session {reference_id}",
    )

    # Sync catalog model
    if inventory.variant:
        inventory.variant.stock = inventory.quantity_available
        inventory.variant.save(update_fields=["stock", "updated_at"])
    else:
        inventory.product.stock = inventory.quantity_available
        inventory.product.save(update_fields=["stock", "updated_at"])

    return inventory


@transaction.atomic
def release_reserved_stock(
    *,
    inventory_id: int,
    quantity: int,
    reference_id: str = "",
) -> Inventory:
    """
    Releases previously reserved stock back to available inventory
    when checkout expires, gets cancelled, or payment fails.
    """
    if quantity <= 0:
        raise ValidationError(_("Quantity to release must be greater than zero."))

    inventory = Inventory.objects.select_for_update().get(id=inventory_id)

    # Do not release more than currently reserved
    actual_release = min(quantity, inventory.quantity_reserved)
    if actual_release <= 0:
        return inventory

    inventory.quantity_reserved -= actual_release
    inventory.quantity_available += actual_release
    inventory.save(update_fields=["quantity_available", "quantity_reserved", "updated_at"])

    StockTransaction.objects.create(
        inventory=inventory,
        transaction_type=StockTransaction.TransactionType.RELEASED,
        quantity=actual_release,
        reference_id=reference_id,
        balance_after=inventory.quantity_available,
        notes=f"Stock released from checkout session {reference_id}",
    )

    # Sync catalog model
    if inventory.variant:
        inventory.variant.stock = inventory.quantity_available
        inventory.variant.save(update_fields=["stock", "updated_at"])
    else:
        inventory.product.stock = inventory.quantity_available
        inventory.product.save(update_fields=["stock", "updated_at"])

    return inventory


@transaction.atomic
def confirm_stock_sale(
    *,
    inventory_id: int,
    quantity: int,
    reference_id: str = "",
) -> Inventory:
    """
    Finalizes the stock sale upon server-side payment confirmation.
    Transitions units from `quantity_reserved` to `quantity_sold`.
    """
    if quantity <= 0:
        raise ValidationError(_("Quantity must be greater than zero."))

    inventory = Inventory.objects.select_for_update().get(id=inventory_id)

    # If reserved, deduct from reserved; otherwise deduct from available if direct sale
    if inventory.quantity_reserved >= quantity:
        inventory.quantity_reserved -= quantity
    else:
        diff = quantity - inventory.quantity_reserved
        inventory.quantity_reserved = 0
        inventory.quantity_available = max(0, inventory.quantity_available - diff)

    inventory.quantity_sold += quantity
    inventory.save(update_fields=["quantity_available", "quantity_reserved", "quantity_sold", "updated_at"])

    StockTransaction.objects.create(
        inventory=inventory,
        transaction_type=StockTransaction.TransactionType.SOLD,
        quantity=-quantity,
        reference_id=reference_id,
        balance_after=inventory.quantity_available,
        notes=f"Confirmed order sale {reference_id}",
    )

    return inventory


@transaction.atomic
def restock_inventory(
    *,
    inventory_id: int,
    quantity: int,
    reference_id: str = "",
    notes: str = "Inward restock batch",
) -> Inventory:
    """
    Adds incoming supply units to available inventory.
    """
    if quantity <= 0:
        raise ValidationError(_("Restock quantity must be positive."))

    inventory = Inventory.objects.select_for_update().get(id=inventory_id)
    inventory.quantity_available += quantity
    inventory.save(update_fields=["quantity_available", "updated_at"])

    StockTransaction.objects.create(
        inventory=inventory,
        transaction_type=StockTransaction.TransactionType.STOCK_IN,
        quantity=quantity,
        reference_id=reference_id,
        balance_after=inventory.quantity_available,
        notes=notes,
    )

    # Sync catalog model
    if inventory.variant:
        inventory.variant.stock = inventory.quantity_available
        inventory.variant.save(update_fields=["stock", "updated_at"])
    else:
        inventory.product.stock = inventory.quantity_available
        inventory.product.save(update_fields=["stock", "updated_at"])

    return inventory


@transaction.atomic
def adjust_stock(
    *,
    inventory_id: int,
    new_quantity: int,
    notes: str = "Physical audit discrepancy adjustment",
) -> Inventory:
    """
    Manual audit adjustment for inventory counts.
    """
    if new_quantity < 0:
        raise ValidationError(_("Stock count cannot be negative."))

    inventory = Inventory.objects.select_for_update().get(id=inventory_id)
    delta = new_quantity - inventory.quantity_available
    inventory.quantity_available = new_quantity
    inventory.save(update_fields=["quantity_available", "updated_at"])

    StockTransaction.objects.create(
        inventory=inventory,
        transaction_type=StockTransaction.TransactionType.ADJUSTMENT,
        quantity=delta,
        balance_after=inventory.quantity_available,
        notes=notes,
    )

    # Sync catalog model
    if inventory.variant:
        inventory.variant.stock = inventory.quantity_available
        inventory.variant.save(update_fields=["stock", "updated_at"])
    else:
        inventory.product.stock = inventory.quantity_available
        inventory.product.save(update_fields=["stock", "updated_at"])

    return inventory
