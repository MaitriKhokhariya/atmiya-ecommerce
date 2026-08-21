"""
End-to-End Platform Administration & Operational Analytics Tests for Atmiya.
Tests platform-level management, vendor moderation, platform KPIs, and coupon campaigns.
"""
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from apps.vendors.models import Vendor
from apps.vendors.services import approve_vendor, reject_vendor
from apps.catalog.models import Category, Product
from apps.orders.models import Order, SubOrder, OrderItem
from apps.promotions.models import Coupon
from apps.analytics.selectors import (
    get_platform_executive_kpis,
    get_vendor_leaderboard,
    get_category_revenue_distribution,
)
from tests.factories import (
    create_test_admin,
    create_test_customer,
    create_test_vendor,
    create_test_category,
    create_test_product,
    create_test_coupon,
    create_test_address,
)

User = get_user_model()


class AdminOperationsE2ETests(TestCase):
    """E2E Platform Management, Moderation & Financial Reporting Tests."""

    def setUp(self):
        self.client = Client()
        self.admin = create_test_admin(email="platform_admin@atmiya.com")

        self.category = create_test_category(name="Home Appliances", slug="home-appliances")
        self.vendor = create_test_vendor(
            store_name="Premium Appliances Inc",
            commission_percentage=Decimal("15.00"),
        )
        self.product = create_test_product(
            vendor=self.vendor,
            category=self.category,
            name="Smart Air Fryer XL",
            base_price="8000.00",
            stock=20,
        )

    def test_admin_vendor_moderation_flow_e2e(self):
        """
        E2E Vendor Moderation Flow:
        Admin reviews pending applications, approves compliant vendors, and rejects invalid ones.
        """
        # Create 2 pending vendors
        user1 = User.objects.create_user(email="pending1@atmiya.com", password="Password123!", role=User.Role.VENDOR)
        pending1 = Vendor.objects.create(
            user=user1,
            store_name="Valid Pending Store",
            approval_status=Vendor.ApprovalStatus.PENDING,
            support_email="valid@store.com",
            business_address="Address 1",
            commission_percentage=Decimal("10.00"),
        )

        user2 = User.objects.create_user(email="pending2@atmiya.com", password="Password123!", role=User.Role.VENDOR)
        pending2 = Vendor.objects.create(
            user=user2,
            store_name="Spam Store",
            approval_status=Vendor.ApprovalStatus.PENDING,
            support_email="spam@store.com",
            business_address="Fake Address",
            commission_percentage=Decimal("10.00"),
        )

        # Admin Approves Store 1
        approved = approve_vendor(vendor=pending1)
        self.assertEqual(approved.approval_status, Vendor.ApprovalStatus.APPROVED)

        # Admin Rejects Store 2
        rejected = reject_vendor(vendor=pending2, reason="Incomplete business verification documents.")
        self.assertEqual(rejected.approval_status, Vendor.ApprovalStatus.REJECTED)
        self.assertEqual(rejected.rejection_reason, "Incomplete business verification documents.")

    def test_platform_executive_kpis_and_reporting_e2e(self):
        """
        E2E Platform Financial & Commission Analytics:
        Verifies platform-wide GMV, net revenue, platform commission earnings, and vendor payouts.
        """
        customer = create_test_customer(email="buyer_admin_test@atmiya.com")
        address = create_test_address(user=customer)

        # Create 2 completed orders for total GMV = 16,000 (8000 * 2)
        parent_order = Order.objects.create(
            user=customer,
            shipping_full_name=address.full_name,
            shipping_phone=address.phone_number,
            shipping_street_address=address.address_line_1,
            shipping_city=address.city,
            shipping_state=address.state,
            shipping_postal_code=address.postal_code,
            shipping_country=address.country,
            payment_method=Order.PaymentMethod.STRIPE,
            subtotal=Decimal("16000.00"),
            grand_total=Decimal("16000.00"),
            status=Order.OrderStatus.DELIVERED,
        )

        sub_order = SubOrder.objects.create(
            order=parent_order,
            vendor=self.vendor,
            subtotal=Decimal("16000.00"),
            total_amount=Decimal("16000.00"),
            commission_rate=Decimal("15.00"),
            commission_amount=Decimal("2400.00"),  # 15% of 16000
            vendor_payout=Decimal("13600.00"),    # 16000 - 2400
            status=SubOrder.SubOrderStatus.DELIVERED,
        )

        OrderItem.objects.create(
            sub_order=sub_order,
            product=self.product,
            product_name=self.product.name,
            sku=self.product.sku,
            unit_price=Decimal("8000.00"),
            quantity=2,
            total_price=Decimal("16000.00"),
        )

        # Login as Platform Admin
        self.client.login(username="platform_admin@atmiya.com", password="Password123!")

        # Step 1: Query Platform KPIs selector
        kpis = get_platform_executive_kpis()
        self.assertGreaterEqual(kpis["gross_gmv"], Decimal("16000.00"))
        self.assertGreaterEqual(kpis["platform_commission"], Decimal("2400.00"))

        # Step 2: Access Platform Executive Dashboard View
        resp = self.client.get(reverse("analytics:dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Platform Analytics")

        # Step 3: Export Orders CSV
        csv_resp = self.client.get(reverse("analytics:export_orders"))
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("atmiya_orders_report.csv", csv_resp["Content-Disposition"])

    def test_coupon_campaign_management_and_validation_e2e(self):
        """
        E2E Promotional Coupon Campaign:
        Verifies coupon limit tracking and discount mechanics.
        """
        coupon = create_test_coupon(
            code="FESTIVE500",
            discount_type=Coupon.DiscountType.FLAT,
            discount_value=500,
            minimum_order_amount=Decimal("2000.00"),
            usage_limit=2,
        )

        # Usage limit test
        self.assertEqual(coupon.used_count, 0)
        coupon.used_count += 1
        coupon.save()
        coupon.refresh_from_db()
        self.assertEqual(coupon.used_count, 1)
        self.assertTrue(coupon.is_valid_now)

        coupon.used_count += 1
        coupon.save()
        coupon.refresh_from_db()
        self.assertEqual(coupon.used_count, 2)
        # Usage limit reached -> no longer valid
        self.assertFalse(coupon.is_valid_now)
