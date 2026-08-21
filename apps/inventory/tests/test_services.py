from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.inventory.models import Inventory, StockTransaction
from apps.inventory.services import (
    initialize_or_update_inventory,
    reserve_stock,
    release_reserved_stock,
    confirm_stock_sale,
    restock_inventory,
    adjust_stock,
)

User = get_user_model()

class InventoryServicesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="seller_inv_svc@example.com",
            password="Password123!",
            first_name="Inv",
            last_name="Service",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.user,
            store_name="Stock Service Store",
            support_email="service@stock.in",
            business_address="Hyderabad",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Audio")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="True Wireless Earbuds",
            sku="AUDIO-TWS-01",
            brand="SoundPro",
            description="Active noise cancellation earbuds",
            base_price=Decimal("2999.00"),
            stock=20,
        )
        self.inventory = Inventory.objects.get(product=self.product)

    def test_stock_reservation_workflow(self):
        # 1. Initial State: Available=20, Reserved=0
        self.assertEqual(self.inventory.quantity_available, 20)
        self.assertEqual(self.inventory.quantity_reserved, 0)

        # 2. Reserve 5 units for checkout
        reserve_stock(inventory_id=self.inventory.id, quantity=5, reference_id="CHK-101")
        self.inventory.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(self.inventory.quantity_available, 15)
        self.assertEqual(self.inventory.quantity_reserved, 5)
        self.assertEqual(self.product.stock, 15)

        # 3. Confirm Sale: Payment succeeded
        confirm_stock_sale(inventory_id=self.inventory.id, quantity=5, reference_id="ORD-909")
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_available, 15)
        self.assertEqual(self.inventory.quantity_reserved, 0)
        self.assertEqual(self.inventory.quantity_sold, 5)

    def test_stock_release_on_failed_payment(self):
        # Reserve 4 units
        reserve_stock(inventory_id=self.inventory.id, quantity=4, reference_id="CHK-102")
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_available, 16)
        self.assertEqual(self.inventory.quantity_reserved, 4)

        # Payment cancelled / failed -> release
        release_reserved_stock(inventory_id=self.inventory.id, quantity=4, reference_id="CHK-102")
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_available, 20)
        self.assertEqual(self.inventory.quantity_reserved, 0)

    def test_insufficient_stock_reservation_fails_safely(self):
        with self.assertRaises(ValidationError):
            reserve_stock(inventory_id=self.inventory.id, quantity=25, reference_id="CHK-EXCEED")

        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_available, 20)
        self.assertEqual(self.inventory.quantity_reserved, 0)

    def test_restock_and_adjustment(self):
        restock_inventory(inventory_id=self.inventory.id, quantity=30, reference_id="PO-77", notes="New inward shipment")
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_available, 50)

        adjust_stock(inventory_id=self.inventory.id, new_quantity=48, notes="Physical count audit")
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_available, 48)
