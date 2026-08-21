from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.inventory.models import Inventory
from apps.orders.models import Order
from apps.orders.services import create_order_from_cart
from apps.payments.models import Payment
from apps.payments.services import (
    initialize_payment,
    verify_and_confirm_payment,
    handle_payment_failure,
    process_gateway_webhook,
)

User = get_user_model()

class PaymentServicesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="pay_svc_user@example.com",
            password="Password123!",
            first_name="Service",
            last_name="Tester",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="Service Tester",
            phone_number="9876543210",
            address_line_1="202 Sector 62",
            city="Noida",
            state="Uttar Pradesh",
            postal_code="201301",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="pay_svc_vendor@example.com",
            password="Password123!",
            first_name="Pay",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Payment Test Store",
            support_email="vendor@paytest.in",
            business_address="Noida",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Electronics")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Power Bank 20000mAh",
            sku="PB-20K-01",
            brand="Atmiya Power",
            description="Fast charging power bank",
            base_price=Decimal("1999.00"),
            stock=10,
        )
        self.cart = Cart.objects.create(user=self.user)
        add_item_to_cart(cart=self.cart, product=self.product, quantity=1)

        self.order = create_order_from_cart(
            user=self.user,
            cart=self.cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.RAZORPAY,
        )

    def test_payment_success_confirms_inventory_sale(self):
        inv = Inventory.objects.get(product=self.product)
        self.assertEqual(inv.quantity_available, 9)
        self.assertEqual(inv.quantity_reserved, 1)

        # Initialize and Verify Payment
        payment = initialize_payment(order=self.order, payment_method=Payment.PaymentMethod.RAZORPAY)
        verify_and_confirm_payment(
            order=self.order,
            transaction_id="pay_test_12345",
            gateway_order_id=payment.gateway_order_id,
        )

        payment.refresh_from_db()
        self.order.refresh_from_db()
        inv.refresh_from_db()

        self.assertEqual(payment.payment_status, Payment.PaymentStatus.SUCCESS)
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(inv.quantity_available, 9)
        self.assertEqual(inv.quantity_reserved, 0)
        self.assertEqual(inv.quantity_sold, 1)

    def test_payment_failure_releases_reserved_inventory(self):
        inv = Inventory.objects.get(product=self.product)
        self.assertEqual(inv.quantity_available, 9)
        self.assertEqual(inv.quantity_reserved, 1)

        # Simulate Payment Failure
        payment = initialize_payment(order=self.order, payment_method=Payment.PaymentMethod.RAZORPAY)
        handle_payment_failure(order=self.order, error_message="Insufficient funds in customer card")

        payment.refresh_from_db()
        self.order.refresh_from_db()
        inv.refresh_from_db()

        self.assertEqual(payment.payment_status, Payment.PaymentStatus.FAILED)
        self.assertEqual(self.order.status, Order.OrderStatus.CANCELLED)
        # Reserved stock safely returned to available!
        self.assertEqual(inv.quantity_available, 10)
        self.assertEqual(inv.quantity_reserved, 0)

    def test_webhook_processing_idempotency(self):
        payload = {
            "order_number": self.order.order_number,
            "payment_id": "pay_webhook_999",
        }
        # First webhook arrival
        log1 = process_gateway_webhook(
            gateway="RAZORPAY",
            event_id="evt_001",
            event_type="payment.captured",
            payload=payload,
        )
        self.assertTrue(log1.is_processed)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PAID)

        # Duplicate webhook replay
        log2 = process_gateway_webhook(
            gateway="RAZORPAY",
            event_id="evt_001",
            event_type="payment.captured",
            payload=payload,
        )
        self.assertEqual(log1.id, log2.id) # Exact same processed log returned
