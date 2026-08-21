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
from apps.orders.models import Order
from apps.orders.services import create_order_from_cart
from apps.payments.models import Payment

User = get_user_model()

class PaymentAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="pay_api_user@example.com",
            password="Password123!",
            first_name="API",
            last_name="Payer",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="API Payer",
            phone_number="9876543210",
            address_line_1="606 Cyber Hub",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560100",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="pay_api_vendor@example.com",
            password="Password123!",
            first_name="Seller",
            last_name="API",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="API Payment Store",
            support_email="apipay@store.in",
            business_address="Bengaluru",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Beauty")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Organic Face Serum 30ml",
            sku="SRM-ORG-01",
            brand="Atmiya Glow",
            description="Pure vitamin C serum",
            base_price=Decimal("899.00"),
            stock=30,
        )
        self.cart = Cart.objects.create(user=self.user)
        add_item_to_cart(cart=self.cart, product=self.product, quantity=1)

        self.order = create_order_from_cart(
            user=self.user,
            cart=self.cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.RAZORPAY,
        )

    def test_api_payment_initiate_and_verify(self):
        self.client.login(email="pay_api_user@example.com", password="Password123!")

        # 1. Initiate
        init_url = reverse("payments:api_payment_initiate", kwargs={"order_number": self.order.order_number})
        resp = self.client.post(init_url, {"payment_method": "RAZORPAY"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["payment_status"], "PENDING")

        # 2. Verify
        verify_url = reverse("payments:api_payment_verify")
        data = {
            "order_number": self.order.order_number,
            "transaction_id": "pay_api_verified_123",
            "gateway_order_id": resp.data["gateway_order_id"],
        }
        resp = self.client.post(verify_url, data)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["payment_status"], "SUCCESS")

        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PAID)

    def test_api_razorpay_webhook(self):
        webhook_url = reverse("payments:webhook_razorpay")
        data = {
            "event": "payment.captured",
            "payment_id": "pay_webhook_api_555",
            "order_number": self.order.order_number,
        }
        resp = self.client.post(webhook_url, data, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertTrue(resp.data["is_processed"])

        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PAID)
