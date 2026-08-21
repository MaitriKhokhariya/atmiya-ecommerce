from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.inventory.models import Inventory

User = get_user_model()

class InventoryAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="seller_inv_api@example.com",
            password="Password123!",
            first_name="API",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.user,
            store_name="API Inventory Store",
            support_email="api@inventory.in",
            business_address="Bengaluru",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Cables")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Braided USB-C Cable 2M",
            sku="CBL-USBC-2M",
            brand="CablePro",
            description="100W Fast charging braided nylon cable",
            base_price=Decimal("499.00"),
            stock=40,
        )
        self.inventory = Inventory.objects.get(product=self.product)

    def test_api_vendor_inventory_list(self):
        self.client.login(email="seller_inv_api@example.com", password="Password123!")
        url = reverse("inventory:api_vendor_inventory_list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["sku"], "CBL-USBC-2M")
        self.assertEqual(response.data["results"][0]["quantity_available"], 40)

    def test_api_inventory_restock(self):
        self.client.login(email="seller_inv_api@example.com", password="Password123!")
        url = reverse("inventory:api_inventory_restock", kwargs={"pk": self.inventory.id})
        data = {
            "quantity": 25,
            "reference_id": "PO-API-99",
            "notes": "Restock via mobile app",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["quantity_available"], 65)
