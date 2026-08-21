"""
End-to-End Customer Lifecycle & Shopping Flow Tests for Atmiya E-Commerce Platform.
Tests the entire customer experience across multiple apps and systems.
"""
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model

from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product, ProductVariant
from apps.cart.models import Cart, CartItem
from apps.cart.services import (
    get_or_create_cart,
    add_item_to_cart,
    merge_session_cart_to_user,
)
from apps.orders.models import Order, SubOrder, OrderItem
from apps.orders.services import create_order_from_cart
from apps.reviews.models import Review
from apps.reviews.services import create_or_update_review, vote_review_helpful
from tests.factories import (
    create_test_customer,
    create_test_vendor,
    create_test_category,
    create_test_product,
    create_test_variant,
    create_test_address,
    create_test_coupon,
)

User = get_user_model()


class CustomerLifecycleE2ETests(TestCase):
    """Full End-to-End Tests for Customer Journeys in Atmiya."""

    def setUp(self):
        self.client = Client()
        # Setup Vendors
        self.vendor1 = create_test_vendor(store_name="Atmiya Tech Hub", commission_percentage=Decimal("10.00"))
        self.vendor2 = create_test_vendor(store_name="Atmiya Fashion Studio", commission_percentage=Decimal("15.00"))

        # Setup Catalog
        self.cat_electronics = create_test_category(name="Smartphones", slug="smartphones")
        self.cat_fashion = create_test_category(name="Clothing", slug="clothing")

        self.phone = create_test_product(
            vendor=self.vendor1,
            category=self.cat_electronics,
            name="Atmiya SuperPhone X",
            sku="AT-PH-001",
            base_price="10000.00",
            stock=20,
        )
        self.phone_variant = create_test_variant(
            product=self.phone,
            name="256GB Midnight Black",
            sku="AT-PH-001-256",
            price="12000.00",
            stock=15,
        )

        self.shirt = create_test_product(
            vendor=self.vendor2,
            category=self.cat_fashion,
            name="Classic Cotton Shirt",
            sku="AT-SH-001",
            base_price="2000.00",
            stock=50,
        )

        # Setup Promo Coupon
        self.coupon = create_test_coupon(
            code="ATMIYA10",
            discount_value=10,
            minimum_order_amount=Decimal("1000.00"),
        )

    def test_full_customer_journey_browse_cart_checkout_and_review(self):
        """
        E2E Journey:
        1. Register new customer
        2. Add delivery address
        3. Browse marketplace and search for products
        4. View product details & recommendations
        5. Add item to cart
        6. Apply promo coupon
        7. Place multi-vendor checkout order
        8. Verify inventory decrement and suborder splitting
        9. Order delivery transition & submit verified customer review
        10. Verify average rating update
        """
        # Step 1: Customer Registration & Login
        customer_email = "buyer_e2e@atmiya.com"
        customer_password = "SecurePassword123!"
        reg_resp = self.client.post(reverse("accounts:register"), {
            "email": customer_email,
            "password": customer_password,
            "confirm_password": customer_password,
            "first_name": "Aditya",
            "last_name": "Patel",
            "terms": True,
        })
        customer = User.objects.get(email=customer_email)
        self.assertEqual(customer.role, User.Role.CUSTOMER)

        # Login
        login_success = self.client.login(username=customer_email, password=customer_password)
        self.assertTrue(login_success)

        # Step 2: Add Shipping Address
        address = create_test_address(user=customer, full_name="Aditya Patel", is_default=True)

        # Step 3: Browse Homepage & Search
        home_resp = self.client.get(reverse("catalog:home"))
        self.assertEqual(home_resp.status_code, 200)

        search_resp = self.client.get(reverse("search:results") + "?q=SuperPhone")
        self.assertEqual(search_resp.status_code, 200)
        self.assertContains(search_resp, "Atmiya SuperPhone X")

        # Step 4: View Product Detail
        product_resp = self.client.get(reverse("catalog:product_detail", kwargs={"slug": self.phone.slug}))
        self.assertEqual(product_resp.status_code, 200)
        self.assertContains(product_resp, "Atmiya SuperPhone X")

        # Step 5: Add Product to Cart via Service / View
        cart = get_or_create_cart(user=customer)
        add_item_to_cart(cart=cart, product=self.phone, variant=self.phone_variant, quantity=2)

        # Verify Cart Totals
        cart.refresh_from_db()
        self.assertEqual(cart.total_items_count, 2)
        # Variant price is 12000 * 2 = 24000
        self.assertEqual(cart.subtotal, Decimal("24000.00"))

        # Step 6: Apply Promo Coupon
        apply_coupon_resp = self.client.post(reverse("promotions:apply_coupon"), {
            "code": "ATMIYA10"
        }, HTTP_REFERER=reverse("cart:cart_detail"))
        cart.refresh_from_db()
        self.assertIsNotNone(cart.coupon)
        self.assertEqual(cart.coupon.code, "ATMIYA10")

        # Step 7: Multi-Step Checkout / Order Placement
        initial_variant_stock = self.phone_variant.stock  # 15
        order = create_order_from_cart(
            user=customer,
            cart=cart,
            shipping_address=address,
            payment_method=Order.PaymentMethod.COD,
        )

        self.assertIsNotNone(order.order_number)
        self.assertEqual(order.user, customer)

        # Step 8: Verify SubOrders & Stock Decrement
        sub_orders = SubOrder.objects.filter(order=order)
        self.assertEqual(sub_orders.count(), 1)
        sub_order = sub_orders.first()
        self.assertEqual(sub_order.vendor, self.vendor1)
        self.assertEqual(sub_order.items.count(), 1)

        # Verify stock was decremented from 15 to 13
        self.phone_variant.refresh_from_db()
        self.assertEqual(self.phone_variant.stock, initial_variant_stock - 2)

        # Step 9: Order Confirmation View
        conf_resp = self.client.get(reverse("orders:order_confirmation", kwargs={"order_number": order.order_number}))
        self.assertEqual(conf_resp.status_code, 200)
        self.assertContains(conf_resp, order.order_number)

        # Step 10: Transition SubOrder to DELIVERED and Post Verified Review
        sub_order.status = SubOrder.SubOrderStatus.DELIVERED
        sub_order.save()
        order.status = Order.OrderStatus.DELIVERED
        order.save()

        review = create_or_update_review(
            user=customer,
            product=self.phone,
            rating=5,
            title="Outstanding flagship device!",
            comment="Blazing fast speed, premium build, and super crisp camera. Highly recommended!",
        )

        self.assertEqual(review.rating, 5)
        self.assertTrue(review.is_verified_purchase)

        # Verify product rating recalculated
        self.phone.refresh_from_db()
        self.assertEqual(self.phone.average_rating, Decimal("5.00"))
        self.assertEqual(self.phone.total_reviews, 1)

        # Step 11: Vote Helpful by peer customer
        peer_shopper = create_test_customer(email="peer_shopper@atmiya.com")
        voted = vote_review_helpful(user=peer_shopper, review_id=review.id)
        self.assertTrue(voted)
        review.refresh_from_db()
        self.assertEqual(review.helpful_count, 1)

    def test_multi_vendor_cart_split_order_e2e(self):
        """
        E2E Multi-Vendor Splitting:
        1 customer cart with items from 2 vendors produces 1 Parent Order + 2 distinct SubOrders.
        """
        customer = create_test_customer(email="multivendor_buyer@atmiya.com")
        address = create_test_address(user=customer)

        cart = get_or_create_cart(user=customer)
        # Add Item from Vendor 1 (Phone: 10,000)
        add_item_to_cart(cart=cart, product=self.phone, quantity=1)
        # Add Item from Vendor 2 (Shirt: 2,000)
        add_item_to_cart(cart=cart, product=self.shirt, quantity=3)

        cart.refresh_from_db()
        # 10000 + 6000 = 16000
        self.assertEqual(cart.subtotal, Decimal("16000.00"))

        order = create_order_from_cart(
            user=customer,
            cart=cart,
            shipping_address=address,
            payment_method=Order.PaymentMethod.RAZORPAY,
        )

        # 1 Parent Order
        self.assertEqual(order.grand_total, Decimal("16000.00"))

        # Exactly 2 Vendor SubOrders
        sub_orders = SubOrder.objects.filter(order=order).order_by("vendor__store_name")
        self.assertEqual(sub_orders.count(), 2)

        # Vendor 1 SubOrder
        v1_sub = sub_orders.filter(vendor=self.vendor1).first()
        self.assertIsNotNone(v1_sub)
        self.assertEqual(v1_sub.subtotal, Decimal("10000.00"))
        self.assertEqual(v1_sub.commission_rate, Decimal("10.00"))
        # 10% commission on 10,000 = 1,000
        self.assertEqual(v1_sub.commission_amount, Decimal("1000.00"))
        self.assertEqual(v1_sub.vendor_payout, Decimal("9000.00"))

        # Vendor 2 SubOrder
        v2_sub = sub_orders.filter(vendor=self.vendor2).first()
        self.assertIsNotNone(v2_sub)
        self.assertEqual(v2_sub.subtotal, Decimal("6000.00"))
        self.assertEqual(v2_sub.commission_rate, Decimal("15.00"))
        # 15% commission on 6,000 = 900
        self.assertEqual(v2_sub.commission_amount, Decimal("900.00"))
        self.assertEqual(v2_sub.vendor_payout, Decimal("5100.00"))

    def test_guest_to_authenticated_cart_merge_e2e(self):
        """
        E2E Guest Cart Transfer:
        Items added to session cart by anonymous visitor are seamlessly merged upon login.
        """
        guest_session_key = "test_guest_session_xyz789"
        guest_cart = get_or_create_cart(session_key=guest_session_key)
        add_item_to_cart(cart=guest_cart, product=self.phone, quantity=1)

        customer = create_test_customer(email="registered_user@atmiya.com")
        user_cart = get_or_create_cart(user=customer)
        add_item_to_cart(cart=user_cart, product=self.shirt, quantity=2)

        # Perform Cart Merge
        merged_cart = merge_session_cart_to_user(session_key=guest_session_key, user=customer)

        self.assertEqual(merged_cart.items.count(), 2)
        items_by_product = {item.product.id: item.quantity for item in merged_cart.items.all()}
        self.assertEqual(items_by_product[self.phone.id], 1)
        self.assertEqual(items_by_product[self.shirt.id], 2)
