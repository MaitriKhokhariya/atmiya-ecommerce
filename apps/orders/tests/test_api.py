from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart

User = get_user_model()

class OrderAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="order_api_user@example.com",
            password="Password123!",
            first_name="API",
            last_name="Buyer",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="API Buyer",
            phone_number="9876543210",
            address_line_1="505 Cyber City",
            city="Gurugram",
            state="Haryana",
            postal_code="122002",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="order_api_vendor@example.com",
            password="Password123!",
            first_name="API",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="API Orders Store",
            support_email="api@orders.in",
            business_address="Gurugram",
            commission_percentage=Decimal("12.00"),
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Tech")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Mechanical Keyboard RGB",
            sku="KB-RGB-02",
            brand="Atmiya Key",
            description="Hot swap mechanical keyboard",
            base_price=Decimal("3499.00"),
            stock=15,
        )
        self.cart = Cart.objects.create(user=self.user)
        add_item_to_cart(cart=self.cart, product=self.product, quantity=1)

    def test_api_checkout_and_order_list(self):
        self.client.login(email="order_api_user@example.com", password="Password123!")

        # 1. POST checkout
        checkout_url = reverse("orders:api_checkout")
        data = {
            "shipping_address_id": self.address.id,
            "payment_method": "COD",
            "customer_notes": "API test order",
        }
        resp = self.client.post(checkout_url, data)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn("order_number", resp.data)
        self.assertEqual(len(resp.data["sub_orders"]), 1)

        # 2. GET orders list
        orders_url = reverse("orders:api_order_list")
        resp = self.client.get(orders_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data["results"]), 1)
