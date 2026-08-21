from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.vendors.selectors import (
    get_vendor_dashboard_metrics,
    get_vendor_top_products,
    get_vendor_order_status_distribution,
    get_vendor_recent_sales_trend,
)
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.orders.models import Order
from apps.orders.services import create_order_from_cart, confirm_order_payment

User = get_user_model()

class VendorAnalyticsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.vendor_user = User.objects.create_user(
            email="seller_analytics@example.com",
            password="Password123!",
            first_name="Store",
            last_name="Owner",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Analytics Test Store",
            support_email="analytics@store.in",
            business_address="Pune",
            commission_percentage=Decimal("10.00"),
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.customer = User.objects.create_user(
            email="customer_analyt@example.com",
            password="Password123!",
            first_name="Customer",
            last_name="Buyer",
        )
        self.address = Address.objects.create(
            user=self.customer,
            full_name="Customer Buyer",
            phone_number="9876543210",
            address_line_1="999 Business Hub",
            city="Pune",
            state="Maharashtra",
            postal_code="411045",
            is_default=True,
        )
        self.category = Category.objects.create(name="Tech")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Mechanical Keyboard Elite",
            sku="KB-ELT-01",
            brand="Atmiya Key",
            description="Hot-swappable RGB keyboard",
            base_price=Decimal("4000.00"),
            stock=15,
        )

        # Place 1 order
        cart = Cart.objects.create(user=self.customer)
        add_item_to_cart(cart=cart, product=self.product, quantity=2) # 2 * 4000 = 8000
        self.order = create_order_from_cart(
            user=self.customer,
            cart=cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.COD,
        )
        confirm_order_payment(order=self.order)

    def test_vendor_dashboard_metrics_and_payout_calculation(self):
        metrics = get_vendor_dashboard_metrics(self.vendor)
        # Gross = 8000.00, Commission (10%) = 800.00, Net = 7200.00
        self.assertEqual(metrics["gross_sales"], Decimal("8000.00"))
        self.assertEqual(metrics["commission_paid"], Decimal("800.00"))
        self.assertEqual(metrics["net_payout"], Decimal("7200.00"))
        self.assertEqual(metrics["total_orders"], 1)

    def test_vendor_analytics_api_and_dashboard_views(self):
        self.client.login(email="seller_analytics@example.com", password="Password123!")

        # 1. GET Dashboard HTML
        resp = self.client.get(reverse("vendors:dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "vendors/dashboard.html")
        self.assertContains(resp, "Analytics Test Store")

        # 2. GET Analytics REST API
        api_resp = self.client.get(reverse("vendors:api_vendor_analytics"))
        self.assertEqual(api_resp.status_code, 200)
        self.assertEqual(api_resp.data["metrics"]["total_orders"], 1)
        self.assertIn("sales_trend_7_days", api_resp.data)
