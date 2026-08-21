from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.orders.models import Order
from apps.orders.services import create_order_from_cart, confirm_order_payment
from apps.analytics.selectors import (
    get_platform_executive_kpis,
    get_vendor_leaderboard,
    get_category_revenue_distribution,
    get_platform_sales_velocity,
    get_platform_order_status_distribution,
)

User = get_user_model()

class PlatformAnalyticsSelectorsTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="platform_cust@example.com",
            password="Password123!",
            first_name="Platform",
            last_name="Shopper",
        )
        self.address = Address.objects.create(
            user=self.customer,
            full_name="Platform Shopper",
            phone_number="9876543210",
            address_line_1="100 Financial Hub",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400051",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="platform_seller@example.com",
            password="Password123!",
            first_name="Global",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Global Mega Store",
            support_email="mega@store.in",
            business_address="Mumbai",
            commission_percentage=Decimal("15.00"),
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Electronics")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Ultra Gaming Laptop 16GB",
            sku="LPT-GM-01",
            brand="Atmiya Tech",
            description="High performance gaming laptop",
            base_price=Decimal("60000.00"),
            stock=10,
        )

        cart = Cart.objects.create(user=self.customer)
        add_item_to_cart(cart=cart, product=self.product, quantity=1)
        self.order = create_order_from_cart(
            user=self.customer,
            cart=cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.COD,
        )
        confirm_order_payment(order=self.order)

    def test_platform_kpi_calculations(self):
        kpis = get_platform_executive_kpis()
        # GMV = 60000.00, Commission (15%) = 9000.00, Vendor Payout = 51000.00
        self.assertEqual(kpis["gross_gmv"], Decimal("60000.00"))
        self.assertEqual(kpis["platform_commission"], Decimal("9000.00"))
        self.assertEqual(kpis["vendor_payouts"], Decimal("51000.00"))
        self.assertEqual(kpis["total_orders"], 1)
        self.assertEqual(kpis["total_vendors"], 1)

    def test_vendor_leaderboard(self):
        leaderboard = get_vendor_leaderboard(limit=5)
        self.assertEqual(len(leaderboard), 1)
        self.assertEqual(leaderboard[0]["store_name"], "Global Mega Store")
        self.assertEqual(leaderboard[0]["gmv"], Decimal("60000.00"))
        self.assertEqual(leaderboard[0]["commission"], Decimal("9000.00"))
