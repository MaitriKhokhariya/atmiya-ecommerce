from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product

User = get_user_model()

class CartAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="cart_api_user@example.com",
            password="Password123!",
            first_name="API",
            last_name="Buyer",
        )
        self.vendor_user = User.objects.create_user(
            email="cart_api_vendor@example.com",
            password="Password123!",
            first_name="API",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Cart API Store",
            support_email="api@cart.in",
            business_address="Hyderabad",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Home")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Scented Soy Wax Candle",
            sku="CNDL-SOY-01",
            brand="Atmiya Home",
            description="Lavender & Vanilla calming aroma",
            base_price=Decimal("499.00"),
            stock=50,
        )

    def test_api_cart_operations(self):
        # 1. Add item
        add_url = reverse("cart:api_cart_add")
        resp = self.client.post(add_url, {"product_id": self.product.id, "quantity": 3})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_items_count"], 3)
        self.assertEqual(resp.data["grand_total"], "1497.00") # 3 * 499

        # 2. Get cart
        cart_url = reverse("cart:api_cart")
        resp = self.client.get(cart_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data["items"]), 1)
