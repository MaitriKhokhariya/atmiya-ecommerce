from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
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

class PaymentViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="pay_view_user@example.com",
            password="Password123!",
            first_name="View",
            last_name="Payer",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="View Payer",
            phone_number="9876543210",
            address_line_1="102 Marine Drive",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400020",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="pay_view_vendor@example.com",
            password="Password123!",
            first_name="Store",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="View Pay Store",
            support_email="view@pay.in",
            business_address="Mumbai",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Fashion")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Designer Silk Scarf",
            sku="SCF-SLK-01",
            brand="Atmiya Silk",
            description="Pure mulberry silk scarf",
            base_price=Decimal("1299.00"),
            stock=20,
        )
        self.cart = Cart.objects.create(user=self.user)
        add_item_to_cart(cart=self.cart, product=self.product, quantity=1)

        self.order = create_order_from_cart(
            user=self.user,
            cart=self.cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.RAZORPAY,
        )

    def test_payment_process_view_get_and_post_success(self):
        self.client.login(email="pay_view_user@example.com", password="Password123!")

        # 1. GET Process Page
        response = self.client.get(reverse("payments:payment_process", kwargs={"order_number": self.order.order_number}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "payments/payment_process.html")
        self.assertContains(response, self.order.order_number)

        # 2. POST Authorize Payment
        response = self.client.post(reverse("payments:payment_process", kwargs={"order_number": self.order.order_number}), {
            "action": "success",
            "transaction_id": "pay_test_view_001",
        })
        self.assertEqual(response.status_code, 302)
        self.assertIn("confirmation", response.url)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PAID)
