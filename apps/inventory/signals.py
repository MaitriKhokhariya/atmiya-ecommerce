from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.catalog.models import Product, ProductVariant
from apps.inventory.models import Inventory, StockTransaction

@receiver(post_save, sender=Product)
def sync_product_inventory(sender, instance, created, **kwargs):
    """
    Ensures an Inventory record exists for standalone products (without variants).
    """
    if not instance.has_variants:
        inv, is_new = Inventory.objects.get_or_create(
            product=instance,
            variant=None,
            defaults={
                "vendor": instance.vendor,
                "sku": instance.sku,
                "quantity_available": instance.stock,
                "low_stock_threshold": 5,
            }
        )
        if is_new:
            StockTransaction.objects.create(
                inventory=inv,
                transaction_type=StockTransaction.TransactionType.STOCK_IN,
                quantity=instance.stock,
                balance_after=inv.quantity_available,
                notes="Initial inventory created via Product sync signal",
            )


@receiver(post_save, sender=ProductVariant)
def sync_variant_inventory(sender, instance, created, **kwargs):
    """
    Ensures an Inventory record exists for every product variant.
    """
    inv, is_new = Inventory.objects.get_or_create(
        product=instance.product,
        variant=instance,
        defaults={
            "vendor": instance.product.vendor,
            "sku": instance.sku,
            "quantity_available": instance.stock,
            "low_stock_threshold": 5,
        }
    )
    if is_new:
        StockTransaction.objects.create(
            inventory=inv,
            transaction_type=StockTransaction.TransactionType.STOCK_IN,
            quantity=instance.stock,
            balance_after=inv.quantity_available,
            notes="Initial inventory created via Variant sync signal",
        )
