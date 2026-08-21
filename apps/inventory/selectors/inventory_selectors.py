from typing import Optional
from django.db.models import QuerySet, F
from apps.vendors.models import Vendor
from apps.catalog.models import Product, ProductVariant
from apps.inventory.models import Inventory, StockTransaction

def get_inventory_for_product(product: Product, variant: Optional[ProductVariant] = None) -> Optional[Inventory]:
    """
    Finds the exact inventory record for a product or variant.
    """
    return Inventory.objects.filter(product=product, variant=variant).first()


def get_inventory_by_sku(sku: str) -> Optional[Inventory]:
    """
    Finds inventory by SKU.
    """
    return Inventory.objects.select_related("product", "variant", "vendor").filter(sku=sku.strip().upper()).first()


def get_vendor_inventories(vendor: Vendor) -> QuerySet[Inventory]:
    """
    Returns all stock records belonging to a vendor.
    """
    return Inventory.objects.filter(vendor=vendor).select_related("product", "variant").order_by("quantity_available")


def get_low_stock_inventories(vendor: Optional[Vendor] = None) -> QuerySet[Inventory]:
    """
    Returns records where available stock is below or equal to low stock threshold.
    """
    qs = Inventory.objects.filter(
        quantity_available__gt=0,
        quantity_available__lte=F("low_stock_threshold")
    ).select_related("product", "variant", "vendor")
    if vendor:
        qs = qs.filter(vendor=vendor)
    return qs


def get_out_of_stock_inventories(vendor: Optional[Vendor] = None) -> QuerySet[Inventory]:
    """
    Returns records where available stock is 0.
    """
    qs = Inventory.objects.filter(quantity_available=0).select_related("product", "variant", "vendor")
    if vendor:
        qs = qs.filter(vendor=vendor)
    return qs


def get_inventory_transactions(inventory: Inventory, limit: int = 50) -> QuerySet[StockTransaction]:
    """
    Returns recent audit transactions for an inventory record.
    """
    return inventory.transactions.all().order_by("-created_at")[:limit]
