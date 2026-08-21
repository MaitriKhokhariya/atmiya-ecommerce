from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.promotions.models import Coupon
from apps.promotions.services import (
    create_coupon,
    validate_and_apply_coupon_to_cart,
    remove_coupon_from_cart,
    record_coupon_redemption,
)

User = get_user_model()

class PromotionServicesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="coupon_tester@example.com",
            password="Password123!",
            first_name="Coupon",
            last_name="Tester",
        )
        self.vendor_user = User.objects.create_user(
            email="coupon_vendor@example.com",
            password="Password123!",
            first_name="Vendor",
            last_name="Promo",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Promo Vendor Store",
            support_email="promo@store.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Gadgets")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Wireless Gaming Mouse",
            sku="MOU-GM-01",
            brand="Atmiya Tech",
            description="Ultra fast optical sensor",
            base_price=Decimal("2000.00"),
            discount_price=Decimal("1500.00"),
            stock=20,
        )
        self.cart = Cart.objects.create(user=self.user)
        add_item_to_cart(cart=self.cart, product=self.product, quantity=2) # 2 * 1500 = 3000

        now = timezone.now()
        self.coupon_pct = create_coupon(
            code="MEGA20",
            title="20% Mega Savings",
            discount_type=Coupon.DiscountType.PERCENTAGE,
            discount_value=Decimal("20.00"),
            min_purchase_amount=Decimal("1000.00"),
            max_discount_amount=Decimal("500.00"),
            valid_from=now - timedelta(days=1),
            valid_to=now + timedelta(days=5),
            usage_limit_total=100,
            usage_limit_per_user=1,
        )

    def test_apply_percentage_coupon_with_cap(self):
        validate_and_apply_coupon_to_cart(cart=self.cart, coupon_code="MEGA20", user=self.user)
        self.cart.refresh_from_db()
        self.assertEqual(self.cart.coupon, self.coupon_pct)
        # 20% of 3000 = 600, capped at max_discount 500
        self.assertEqual(self.cart.coupon_discount, Decimal("500.00"))
        # Grand total = 3000 - 500 + 0 shipping = 2500
        self.assertEqual(self.cart.grand_total, Decimal("2500.00"))

    def test_user_usage_limit_enforced(self):
        # 1st redemption
        record_coupon_redemption(
            coupon=self.coupon_pct,
            user=self.user,
            order_reference="ORD-001",
            discount_amount=Decimal("500.00")
        )
        # 2nd attempt should fail (limit is 1 per user)
        with self.assertRaises(ValidationError):
            validate_and_apply_coupon_to_cart(cart=self.cart, coupon_code="MEGA20", user=self.user)
