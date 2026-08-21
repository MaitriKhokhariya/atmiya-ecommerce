from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.inventory.models import Inventory

User = get_user_model()

class InventoryModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="inv_tester@example.com",
            password="Password123!",
            first_name="Inventory",
            last_name="Tester",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.user,
            store_name="Test Store Inventory",
            support_email="test@store.in",
            business_address="Pune",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Gadgets")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Smart Wireless Mouse",
            sku="MOUSE-W-01",
            brand="LogiTech",
            description="Bluetooth & 2.4GHz dual mode",
            base_price=Decimal("1299.00"),
            stock=15,
        )

    def test_inventory_signal_auto_creates_record(self):
        inv = Inventory.objects.filter(product=self.product).first()
        self.assertIsNotNone(inv)
        self.assertEqual(inv.quantity_available, 15)
        self.assertEqual(inv.quantity_reserved, 0)
        self.assertEqual(inv.quantity_sold, 0)
        self.assertFalse(inv.is_low_stock)
        self.assertFalse(inv.is_out_of_stock)

    def test_inventory_health_properties(self):
        inv = Inventory.objects.get(product=self.product)
        inv.quantity_available = 3
        inv.low_stock_threshold = 5
        inv.save()
        self.assertTrue(inv.is_low_stock)
        self.assertFalse(inv.is_out_of_stock)

        inv.quantity_available = 0
        inv.save()
        self.assertFalse(inv.is_low_stock)
        self.assertTrue(inv.is_out_of_stock)
