from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.orders.models import Order
from apps.payments.models import Payment, PaymentWebhookLog
from apps.payments.selectors import (
    get_payment_for_order,
    get_payment_by_transaction_id,
    get_recent_webhook_logs,
)

User = get_user_model()


class PaymentSelectorsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="pay_sel_user@example.com",
            password="Password123!",
            first_name="Select",
            last_name="Tester",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="Select Tester",
            phone_number="9876543210",
            address_line_1="101 Sector 1",
            city="Noida",
            state="Uttar Pradesh",
            postal_code="201301",
            is_default=True,
        )
        self.order = Order.objects.create(
            user=self.user,
            order_number="ORD-PAY-SEL-001",
            subtotal=Decimal("1500.00"),
            grand_total=Decimal("1500.00"),
            payment_method=Order.PaymentMethod.RAZORPAY,
            shipping_full_name="Select Tester",
            shipping_phone="9876543210",
            shipping_street_address="101 Sector 1",
            shipping_city="Noida",
            shipping_state="Uttar Pradesh",
            shipping_postal_code="201301",
        )
        self.payment = Payment.objects.create(
            order=self.order,
            payment_method=Payment.PaymentMethod.RAZORPAY,
            transaction_id="TXN_SEL_12345",
            amount=Decimal("1500.00"),
            payment_status=Payment.PaymentStatus.SUCCESS,
        )
        self.log = PaymentWebhookLog.objects.create(
            gateway="RAZORPAY",
            event_id="evt_12345",
            event_type="payment.captured",
            payload={"id": "pay_123"},
            is_processed=True,
        )

    def test_get_payment_for_order(self):
        payment = get_payment_for_order(self.order)
        self.assertIsNotNone(payment)
        self.assertEqual(payment.id, self.payment.id)
        self.assertEqual(payment.transaction_id, "TXN_SEL_12345")

    def test_get_payment_by_transaction_id(self):
        payment = get_payment_by_transaction_id("TXN_SEL_12345")
        self.assertIsNotNone(payment)
        self.assertEqual(payment.order.id, self.order.id)

        non_existent = get_payment_by_transaction_id("TXN_NON_EXIST")
        self.assertIsNone(non_existent)

    def test_get_recent_webhook_logs(self):
        logs = get_recent_webhook_logs(limit=10)
        self.assertGreaterEqual(logs.count(), 1)
        self.assertEqual(logs.first().id, self.log.id)
