from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from apps.cart.models import Cart
from apps.cart.tasks import cleanup_expired_guest_carts_task

class CartCeleryTasksTests(TestCase):
    def test_cleanup_expired_guest_carts_task(self):
        # 1. Active guest cart
        active_cart = Cart.objects.create(session_key="active_session_123")
        
        # 2. Expired guest cart (40 days old)
        old_cart = Cart.objects.create(session_key="expired_session_456")
        Cart.objects.filter(id=old_cart.id).update(updated_at=timezone.now() - timedelta(days=40))

        self.assertEqual(Cart.objects.count(), 2)

        # Run task
        result = cleanup_expired_guest_carts_task(days=30)
        self.assertIn("Purged 1", result)

        self.assertEqual(Cart.objects.count(), 1)
        self.assertTrue(Cart.objects.filter(id=active_cart.id).exists())
        self.assertFalse(Cart.objects.filter(id=old_cart.id).exists())
