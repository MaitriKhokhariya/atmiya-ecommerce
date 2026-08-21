from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.recommendations.services import record_product_view
from apps.recommendations.selectors import get_recommended_for_user

User = get_user_model()

class PersonalizationRecommendationsTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="person_cust@example.com",
            password="Password123!",
            first_name="Browse",
            last_name="User",
        )
        self.vendor_user = User.objects.create_user(
            email="person_seller@example.com",
            password="Password123!",
            first_name="Browse",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Browse Store",
            support_email="browse@store.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category_gaming = Category.objects.create(name="Gaming")
        self.category_kitchen = Category.objects.create(name="Kitchen")

        self.gaming_mouse = Product.objects.create(
            vendor=self.vendor,
            category=self.category_gaming,
            name="Gaming Mouse 16K DPI",
            sku="GM-01",
            brand="RazerLogi",
            base_price=Decimal("1500.00"),
            stock=10,
        )
        self.gaming_keyboard = Product.objects.create(
            vendor=self.vendor,
            category=self.category_gaming,
            name="Mechanical Gaming Keyboard RGB",
            sku="KB-01",
            brand="RazerLogi",
            base_price=Decimal("3500.00"),
            stock=15,
        )
        self.blender = Product.objects.create(
            vendor=self.vendor,
            category=self.category_kitchen,
            name="Nutri Blender 500W",
            sku="KIT-01",
            brand="Philips",
            base_price=Decimal("2000.00"),
            stock=8,
        )

    def test_personalized_recommendations_based_on_view_logs(self):
        # 1. User views gaming mouse
        record_product_view(product=self.gaming_mouse, user=self.customer)

        # 2. Recommended for user should suggest gaming keyboard (same category & brand)
        recs = get_recommended_for_user(user=self.customer, limit=4)
        rec_ids = [p.id for p in recs]
        self.assertIn(self.gaming_keyboard.id, rec_ids)
