from decimal import Decimal
from datetime import timedelta
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.promotions.models import Coupon

User = get_user_model()

class PromotionAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="promo_api_user@example.com",
            password="Password123!",
            first_name="Promo",
            last_name="Buyer",
        )
        self.vendor_user = User.objects.create_user(
            email="promo_api_vendor@example.com",
            password="Password123!",
            first_name="Promo",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Promo API Store",
            support_email="api@promo.in",
            business_address="Noida",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Speakers")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Bluetooth Waterproof Speaker",
            sku="SPK-BT-01",
            brand="Atmiya Audio",
            description="24W Deep Bass IPX7 Waterproof",
            base_price=Decimal("2499.00"),
            stock=25,
        )
        now = timezone.now()
        self.coupon = Coupon.objects.create(
            code="API15",
            title="15% Off Audio",
            discount_type=Coupon.DiscountType.PERCENTAGE,
            discount_value=Decimal("15.00"),
            min_purchase_amount=Decimal("1000.00"),
            valid_from=now - timedelta(days=1),
            valid_to=now + timedelta(days=5),
            usage_limit_total=50,
            usage_limit_per_user=1,
        )

    def test_api_coupon_list_and_apply(self):
        # 1. List coupons
        resp = self.client.get(reverse("promotions:api_coupon_list"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data["results"]), 1)
        self.assertEqual(resp.data["results"][0]["code"], "API15")

        # 2. Add item to cart
        self.client.post(reverse("cart:api_cart_add"), {"product_id": self.product.id, "quantity": 1})

        # 3. Apply coupon
        resp = self.client.post(reverse("promotions:api_apply_coupon"), {"code": "API15"})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("applied successfully", resp.data["message"])

        # 4. Remove coupon
        resp = self.client.delete(reverse("promotions:api_remove_coupon"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("Coupon removed", resp.data["message"])
