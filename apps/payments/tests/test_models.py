from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.orders.models import Order
from apps.payments.models import Payment, PaymentWebhookLog

User = get_user_model()

class PaymentModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="pay_model_user@example.com",
            password="Password123!",
            first_name="Pay",
            last_name="Tester",
        )
        self.order = Order.objects.create(
            user=self.user,
            subtotal=Decimal("1500.00"),
            grand_total=Decimal("1500.00"),
            shipping_full_name="Pay Tester",
            shipping_phone="9876543210",
            shipping_street_address="123 Financial District",
            shipping_city="Hyderabad",
            shipping_state="Telangana",
            shipping_postal_code="500032",
        )

    def test_payment_creation_and_properties(self):
        payment = Payment.objects.create(
            order=self.order,
            payment_method=Payment.PaymentMethod.RAZORPAY,
            payment_status=Payment.PaymentStatus.PENDING,
            amount=Decimal("1500.00"),
        )
        self.assertIsNotNone(payment.idempotency_key)
        self.assertFalse(payment.is_successful)

        payment.payment_status = Payment.PaymentStatus.SUCCESS
        payment.save()
        self.assertTrue(payment.is_successful)
