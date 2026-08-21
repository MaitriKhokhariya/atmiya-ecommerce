from decimal import Decimal
from datetime import timedelta
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.promotions.models import Coupon

User = get_user_model()

class PromotionViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="promo_view_user@example.com",
            password="Password123!",
            first_name="Promo",
            last_name="Viewer",
        )
        self.vendor_user = User.objects.create_user(
            email="promo_view_vendor@example.com",
            password="Password123!",
            first_name="Promo",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Promo View Store",
            support_email="view@promo.in",
            business_address="Pune",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Watches")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Smart Fitness Band",
            sku="BND-FIT-01",
            brand="Atmiya Pulse",
            description="Heart rate and sleep tracking",
            base_price=Decimal("1999.00"),
            discount_price=Decimal("1499.00"),
            stock=30,
        )
        now = timezone.now()
        self.coupon = Coupon.objects.create(
            code="DEAL100",
            title="Flat ₹100 Off",
            discount_type=Coupon.DiscountType.FLAT,
            discount_value=Decimal("100.00"),
            min_purchase_amount=Decimal("500.00"),
            valid_from=now - timedelta(days=1),
            valid_to=now + timedelta(days=5),
            usage_limit_total=50,
            usage_limit_per_user=2,
        )

    def test_coupon_deals_page(self):
        response = self.client.get(reverse("promotions:coupon_deals"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "promotions/coupon_list.html")
        self.assertContains(response, "DEAL100")

    def test_apply_coupon_post_flow(self):
        self.client.login(email="promo_view_user@example.com", password="Password123!")
        # Add item to cart first
        self.client.post(reverse("cart:cart_add"), {"product_id": self.product.id, "quantity": 1})

        # Apply coupon
        response = self.client.post(reverse("promotions:apply_coupon"), {"coupon_code": "DEAL100"})
        self.assertEqual(response.status_code, 302)

        cart = Cart.objects.get(user=self.user)
        self.assertEqual(cart.coupon, self.coupon)
        self.assertEqual(cart.coupon_discount, Decimal("100.00"))
