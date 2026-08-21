from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.inventory.models import Inventory

User = get_user_model()

class InventoryViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="seller_inv_ui@example.com",
            password="Password123!",
            first_name="Stock",
            last_name="Manager",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.user,
            store_name="Stock Manager Store",
            support_email="manager@stock.in",
            business_address="Noida",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Accessories")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Laptop Stand Aluminum",
            sku="STAND-ALU-01",
            brand="ErgoDesk",
            description="Adjustable aluminum laptop riser",
            base_price=Decimal("1599.00"),
            stock=12,
        )
        self.inventory = Inventory.objects.get(product=self.product)

    def test_vendor_inventory_list_view(self):
        self.client.login(email="seller_inv_ui@example.com", password="Password123!")
        response = self.client.get(reverse("inventory:vendor_inventory_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "inventory/vendor_inventory_list.html")
        self.assertContains(response, "Laptop Stand Aluminum")
        self.assertContains(response, "STAND-ALU-01")

    def test_vendor_inventory_restock_post(self):
        self.client.login(email="seller_inv_ui@example.com", password="Password123!")
        response = self.client.post(reverse("inventory:vendor_inventory_list"), {
            "action": "restock",
            "inventory_id": self.inventory.id,
            "quantity": 10,
            "notes": "Web restock batch 4",
        })
        self.assertEqual(response.status_code, 302)
        self.inventory.refresh_from_db()
        self.assertEqual(self.inventory.quantity_available, 22)

    def test_inventory_audit_log_view(self):
        self.client.login(email="seller_inv_ui@example.com", password="Password123!")
        response = self.client.get(reverse("inventory:inventory_audit_log", kwargs={"pk": self.inventory.id}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "inventory/inventory_audit_log.html")
        self.assertContains(response, "STAND-ALU-01")
