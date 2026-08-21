from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.core import mail
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.inventory.models import Inventory
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.orders.models import Order
from apps.orders.services import create_order_from_cart
from apps.orders.tasks import (
    send_order_confirmation_email_task,
    send_vendor_order_notification_task,
    auto_cancel_unpaid_orders_task,
)

User = get_user_model()

class OrderCeleryTasksTests(TestCase):
    def setUp(self):
        mail.outbox.clear()
        self.customer = User.objects.create_user(
            email="celery_customer@example.com",
            password="Password123!",
            first_name="Celery",
            last_name="Shopper",
        )
        self.address = Address.objects.create(
            user=self.customer,
            full_name="Celery Shopper",
            phone_number="9876543210",
            address_line_1="101 Task Hub",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560001",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="celery_vendor@example.com",
            password="Password123!",
            first_name="Task",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Celery Test Store",
            support_email="vendor_support@taskstore.in",
            business_address="Bengaluru",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Tech")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Smart Fitness Band",
            sku="FIT-BND-01",
            brand="Atmiya Fit",
            description="Fitness tracker with heart rate monitor",
            base_price=Decimal("1999.00"),
            stock=20,
        )

        cart = Cart.objects.create(user=self.customer)
        add_item_to_cart(cart=cart, product=self.product, quantity=1)
        self.order = create_order_from_cart(
            user=self.customer,
            cart=cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.RAZORPAY,
        )

    def test_send_order_confirmation_and_vendor_notification_emails(self):
        # 1. Customer Email
        result1 = send_order_confirmation_email_task(self.order.id)
        self.assertIn("Order confirmation email sent", result1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["celery_customer@example.com"])

        # 2. Vendor Notification Email
        sub_order = self.order.sub_orders.first()
        result2 = send_vendor_order_notification_task(sub_order.id)
        self.assertIn("Vendor notification sent", result2)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[1].to, ["vendor_support@taskstore.in"])

    def test_auto_cancel_unpaid_orders_task(self):
        inv = Inventory.objects.get(product=self.product)
        self.assertEqual(inv.quantity_available, 19)
        self.assertEqual(inv.quantity_reserved, 1)

        # Manually backdate order creation to simulate 45-minute timeout
        Order.objects.filter(id=self.order.id).update(created_at=timezone.now() - timedelta(minutes=45))

        # Run periodic auto-cancellation task
        result = auto_cancel_unpaid_orders_task(expiry_minutes=30)
        self.assertIn("auto-cancelled 1", result)

        self.order.refresh_from_db()
        inv.refresh_from_db()

        self.assertEqual(self.order.status, Order.OrderStatus.CANCELLED)
        # Reserved inventory safely returned to available!
        self.assertEqual(inv.quantity_available, 20)
        self.assertEqual(inv.quantity_reserved, 0)
