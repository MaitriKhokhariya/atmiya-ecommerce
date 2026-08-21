from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from apps.promotions.models import Coupon

class CouponModelTests(TestCase):
    def setUp(self):
        now = timezone.now()
        self.coupon = Coupon.objects.create(
            code="SAVE10",
            title="10% Off Everything",
            discount_type=Coupon.DiscountType.PERCENTAGE,
            discount_value=Decimal("10.00"),
            min_purchase_amount=Decimal("500.00"),
            max_discount_amount=Decimal("200.00"),
            valid_from=now - timedelta(days=1),
            valid_to=now + timedelta(days=7),
            usage_limit_total=50,
            usage_limit_per_user=1,
        )

    def test_coupon_validity_properties(self):
        self.assertTrue(self.coupon.is_valid_now)
        self.assertFalse(self.coupon.is_expired)
        self.assertFalse(self.coupon.is_usage_exhausted)

        # Deactivate
        self.coupon.is_active = False
        self.coupon.save()
        self.assertFalse(self.coupon.is_valid_now)
