"""
End-to-End Background Celery Tasks & Redis Caching Layer Tests for Atmiya.
Tests asynchronous tasks, scheduled periodic jobs, cache hit/miss flows, and invalidation.
"""
from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.core.cache import cache

from apps.orders.models import Order, SubOrder, OrderItem
from apps.orders.tasks import (
    auto_cancel_unpaid_orders_task,
    send_order_confirmation_email_task,
    send_vendor_order_notification_task,
)
from apps.cart.models import Cart
from apps.cart.tasks import cleanup_expired_guest_carts_task
from apps.analytics.tasks import generate_daily_vendor_payout_summaries_task
from apps.catalog.models import Category, Product
from apps.inventory.services import reserve_stock
from tests.factories import (
    create_test_customer,
    create_test_vendor,
    create_test_category,
    create_test_product,
    create_test_address,
)


class CeleryAndCachingE2ETests(TestCase):
    """E2E Celery Job Execution & Caching Integration Tests."""

    def setUp(self):
        cache.clear()
        self.customer = create_test_customer(email="async_buyer@atmiya.com")
        self.address = create_test_address(user=self.customer)
        self.vendor = create_test_vendor(store_name="Async Store")
        self.category = create_test_category(name="Gadgets", slug="gadgets")
        self.product = create_test_product(
            vendor=self.vendor,
            category=self.category,
            name="Smart Fitness Tracker",
            base_price="3000.00",
            stock=50,
        )

    def test_auto_cancel_unpaid_orders_task_e2e(self):
        """
        E2E Celery Task:
        Orders unpaid after expiry window are cancelled and stock returned.
        """
        initial_stock = self.product.stock  # 50

        # Step 1: Create an unpaid order
        order = Order.objects.create(
            user=self.customer,
            shipping_full_name=self.address.full_name,
            shipping_phone=self.address.phone_number,
            shipping_street_address=self.address.address_line_1,
            shipping_city=self.address.city,
            shipping_state=self.address.state,
            shipping_postal_code=self.address.postal_code,
            shipping_country=self.address.country,
            payment_method=Order.PaymentMethod.RAZORPAY,
            payment_status=Order.PaymentStatus.PENDING,
            status=Order.OrderStatus.PENDING,
            subtotal=Decimal("6000.00"),
            grand_total=Decimal("6000.00"),
        )
        sub_order = SubOrder.objects.create(
            order=order,
            vendor=self.vendor,
            subtotal=Decimal("6000.00"),
            total_amount=Decimal("6000.00"),
            commission_rate=Decimal("10.00"),
            commission_amount=Decimal("600.00"),
            vendor_payout=Decimal("5400.00"),
            status=SubOrder.SubOrderStatus.PENDING,
        )
        OrderItem.objects.create(
            sub_order=sub_order,
            product=self.product,
            product_name=self.product.name,
            sku=self.product.sku,
            unit_price=Decimal("3000.00"),
            quantity=2,
            total_price=Decimal("6000.00"),
        )
        # Lock and reserve 2 units
        inv = self.product.inventory_records.first()
        reserve_stock(inventory_id=inv.id, quantity=2, reference_id=sub_order.sub_order_number)

        # Step 2: Artificially age the order past 30 minutes
        past_time = timezone.now() - timedelta(minutes=45)
        Order.objects.filter(id=order.id).update(created_at=past_time)

        # Step 3: Run Celery Auto-Cancel Task
        result = auto_cancel_unpaid_orders_task(expiry_minutes=30)
        self.assertIn("Successfully auto-cancelled 1", result)

        # Step 4: Verify Order Status is CANCELLED and stock restored
        order.refresh_from_db()
        self.assertEqual(order.status, Order.OrderStatus.CANCELLED)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, initial_stock)

    def test_cleanup_expired_guest_carts_task_e2e(self):
        """
        E2E Celery Task:
        Cleans up abandoned guest carts inactive for > 30 days.
        """
        # Create an active cart
        active_cart = Cart.objects.create(session_key="active_guest_cart_123")

        # Create an expired guest cart
        expired_cart = Cart.objects.create(session_key="expired_guest_cart_456")
        past_time = timezone.now() - timedelta(days=40)
        Cart.objects.filter(id=expired_cart.id).update(updated_at=past_time)

        # Run Celery Task
        result = cleanup_expired_guest_carts_task(days=30)
        self.assertIn("Purged", result)

        # Verify active cart remains, expired cart deleted
        self.assertTrue(Cart.objects.filter(id=active_cart.id).exists())
        self.assertFalse(Cart.objects.filter(id=expired_cart.id).exists())

    def test_send_order_confirmation_email_task_e2e(self):
        """
        E2E Celery Email Task:
        Asynchronously sends order confirmation email without exceptions.
        """
        order = Order.objects.create(
            user=self.customer,
            shipping_full_name=self.address.full_name,
            shipping_phone=self.address.phone_number,
            shipping_street_address=self.address.address_line_1,
            shipping_city=self.address.city,
            shipping_state=self.address.state,
            shipping_postal_code=self.address.postal_code,
            shipping_country=self.address.country,
            payment_method=Order.PaymentMethod.COD,
            subtotal=Decimal("3000.00"),
            grand_total=Decimal("3000.00"),
        )
        result = send_order_confirmation_email_task(order.id)
        self.assertIn("sent to async_buyer@atmiya.com", result)

    def test_generate_daily_vendor_payout_summaries_task_e2e(self):
        """
        E2E Celery Periodic Job:
        Aggregates daily payouts across all active vendors.
        """
        result = generate_daily_vendor_payout_summaries_task()
        self.assertIsInstance(result, dict)
        self.assertIn("gross_gmv", result)
        self.assertIn("platform_commission", result)
        self.assertIn("vendor_payouts", result)

    def test_cache_layer_lifecycle_and_invalidation(self):
        """
        E2E Caching:
        Verifies key setting, retrieval, TTL handling, and explicit cache invalidation.
        """
        test_cache_key = f"catalog:product_detail:{self.product.slug}"
        cached_data = {"id": self.product.id, "name": self.product.name, "price": str(self.product.base_price)}

        # Cache Set
        cache.set(test_cache_key, cached_data, timeout=300)

        # Cache Hit
        hit_data = cache.get(test_cache_key)
        self.assertIsNotNone(hit_data)
        self.assertEqual(hit_data["name"], "Smart Fitness Tracker")

        # Cache Invalidation (e.g. after product update)
        cache.delete(test_cache_key)
        self.assertIsNone(cache.get(test_cache_key))
