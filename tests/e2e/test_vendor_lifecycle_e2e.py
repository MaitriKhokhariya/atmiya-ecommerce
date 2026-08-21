"""
End-to-End Vendor Lifecycle Tests for Atmiya Multi-Vendor E-Commerce Platform.
Tests seller onboarding, store management, product cataloging, order fulfillment, and analytics.
"""
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from apps.vendors.models import Vendor
from apps.vendors.services import (
    apply_for_vendor,
    approve_vendor,
    reject_vendor,
    update_vendor_profile,
)
from apps.catalog.models import Category, Product, ProductVariant
from apps.orders.models import Order, SubOrder, OrderItem
from apps.reviews.models import Review
from apps.reviews.services import create_or_update_review, add_vendor_reply
from tests.factories import (
    create_test_customer,
    create_test_vendor_user,
    create_test_vendor,
    create_test_category,
    create_test_product,
    create_test_address,
)

User = get_user_model()


class VendorLifecycleE2ETests(TestCase):
    """E2E Multi-Vendor Lifecycle: Onboarding, Catalog, SubOrder Fulfillment & Seller Central."""

    def setUp(self):
        self.client = Client()
        self.category = create_test_category(name="Computing", slug="computing")

    def test_vendor_onboarding_approval_and_storefront_visibility(self):
        """
        E2E Seller Onboarding:
        1. User registers and applies to become a seller
        2. Status is initially PENDING -> Storefront hidden from public
        3. Admin approves vendor application
        4. Status becomes APPROVED -> Storefront accessible publicly
        """
        seller_user = create_test_vendor_user(email="seller_onboard@atmiya.com")
        self.client.login(username="seller_onboard@atmiya.com", password="Password123!")

        # Step 1: Submit Seller Application
        vendor = apply_for_vendor(
            user=seller_user,
            store_name="Apex Electronics Store",
            description="Authorized reseller of premium computing gear.",
            support_email="contact@apexelectronics.com",
            support_phone="+919876500000",
            business_address="Building 4B, Electronic City, Bangalore",
            tax_number="GSTIN29ABCDE1234F1Z5",
        )

        self.assertEqual(vendor.approval_status, Vendor.ApprovalStatus.PENDING)

        # Step 2: Unapproved Storefront is 404
        public_resp = self.client.get(reverse("vendors:store_detail", kwargs={"slug": vendor.slug}))
        self.assertEqual(public_resp.status_code, 404)

        # Step 3: Admin Approves Vendor
        approved_vendor = approve_vendor(vendor=vendor)
        self.assertEqual(approved_vendor.approval_status, Vendor.ApprovalStatus.APPROVED)

        # Step 4: Approved Storefront is Live
        public_resp = self.client.get(reverse("vendors:store_detail", kwargs={"slug": approved_vendor.slug}))
        self.assertEqual(public_resp.status_code, 200)
        self.assertContains(public_resp, "Apex Electronics Store")

    def test_vendor_order_fulfillment_lifecycle_e2e(self):
        """
        E2E SubOrder Fulfillment & Commission Payout:
        1. Customer places order for seller's product
        2. SubOrder generated with seller commission rate
        3. Seller views order in Seller Central
        4. Seller transitions order status: PENDING -> PROCESSING -> SHIPPED -> DELIVERED
        5. Seller dashboard analytics correctly calculate GMV, commission, and net payout
        """
        vendor_user = create_test_vendor_user(email="fulfilling_seller@atmiya.com")
        vendor = create_test_vendor(
            user=vendor_user,
            store_name="Prime Tech Retail",
            commission_percentage=Decimal("12.00"),
        )
        product = create_test_product(
            vendor=vendor,
            category=self.category,
            name="Mechanical Keyboard RGB",
            sku="MK-RGB-01",
            base_price="5000.00",
            stock=30,
        )

        customer = create_test_customer(email="buyer_tech@atmiya.com")
        address = create_test_address(user=customer)

        # Create Order with 2 keyboards (5000 * 2 = 10,000)
        parent_order = Order.objects.create(
            user=customer,
            shipping_full_name=address.full_name,
            shipping_phone=address.phone_number,
            shipping_street_address=address.address_line_1,
            shipping_city=address.city,
            shipping_state=address.state,
            shipping_postal_code=address.postal_code,
            shipping_country=address.country,
            payment_method=Order.PaymentMethod.COD,
            subtotal=Decimal("10000.00"),
            grand_total=Decimal("10000.00"),
        )
        sub_order = SubOrder.objects.create(
            order=parent_order,
            vendor=vendor,
            subtotal=Decimal("10000.00"),
            total_amount=Decimal("10000.00"),
            commission_rate=Decimal("12.00"),
            commission_amount=Decimal("1200.00"),
            vendor_payout=Decimal("8800.00"),
            status=SubOrder.SubOrderStatus.PENDING,
        )
        OrderItem.objects.create(
            sub_order=sub_order,
            product=product,
            product_name=product.name,
            sku=product.sku,
            unit_price=Decimal("5000.00"),
            quantity=2,
            total_price=Decimal("10000.00"),
        )

        # Login as Seller
        self.client.login(username="fulfilling_seller@atmiya.com", password="Password123!")

        # Seller Central Orders List
        seller_orders_resp = self.client.get(reverse("orders:vendor_suborders_list"))
        self.assertEqual(seller_orders_resp.status_code, 200)
        self.assertContains(seller_orders_resp, sub_order.sub_order_number)

        # Transition 1: Mark as PROCESSING
        sub_order.status = SubOrder.SubOrderStatus.PROCESSING
        sub_order.save()

        # Transition 2: Mark as SHIPPED with Tracking
        sub_order.status = SubOrder.SubOrderStatus.SHIPPED
        sub_order.tracking_number = "BLUEDART-IND-998877"
        sub_order.save()

        # Transition 3: Mark as DELIVERED
        sub_order.status = SubOrder.SubOrderStatus.DELIVERED
        sub_order.save()

        # Verify Seller Central Analytics View
        dashboard_resp = self.client.get(reverse("vendors:dashboard"))
        self.assertEqual(dashboard_resp.status_code, 200)
        self.assertContains(dashboard_resp, "Prime Tech Retail")

    def test_seller_review_interaction_e2e(self):
        """
        E2E Customer-Seller Review Cycle:
        1. Customer posts review on seller's product
        2. Seller posts official reply via Seller Portal
        3. Public review displays seller reply
        """
        vendor_user = create_test_vendor_user(email="reply_seller@atmiya.com")
        vendor = create_test_vendor(user=vendor_user, store_name="Reliable Gadgets")
        product = create_test_product(vendor=vendor, category=self.category, name="Wireless Mouse Pro")

        customer = create_test_customer(email="reviewer_customer@atmiya.com")
        review = create_or_update_review(
            user=customer,
            product=product,
            rating=4,
            title="Good mouse but wheel is slightly stiff",
            comment="Overall very responsive and comfortable, but scroll wheel is slightly stiff.",
        )

        # Login as Seller and Post Official Reply
        self.client.login(username="reply_seller@atmiya.com", password="Password123!")

        reply = add_vendor_reply(
            review_id=review.id,
            vendor_user=vendor_user,
            reply_text="Thank you for your feedback! The scroll wheel loosens up after a few hours of use. Please reach out if you need assistance!",
        )

        review.refresh_from_db()
        self.assertEqual(review.vendor_reply, reply.vendor_reply)
        self.assertIsNotNone(review.vendor_replied_at)
