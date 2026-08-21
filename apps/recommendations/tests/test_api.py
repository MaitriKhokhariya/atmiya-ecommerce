from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product

User = get_user_model()

class RecommendationAPITests(APITestCase):
    def setUp(self):
        self.vendor_user = User.objects.create_user(
            email="rec_api_vendor@example.com",
            password="Password123!",
            first_name="API",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Rec API Store",
            support_email="recapi@store.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Books")
        self.book1 = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Django Enterprise Architecture Guide",
            sku="BK-DJG-01",
            brand="Atmiya Press",
            base_price=Decimal("799.00"),
            stock=30,
        )
        self.book2 = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Python Concurrency & Async Mastery",
            sku="BK-PY-01",
            brand="Atmiya Press",
            base_price=Decimal("899.00"),
            stock=30,
        )

    def test_api_recommendation_endpoints(self):
        # 1. Frequently Bought Together
        resp1 = self.client.get(reverse("recommendations:api_frequently_bought_together") + f"?product_id={self.book1.id}")
        self.assertEqual(resp1.status_code, status.HTTP_200_OK)

        # 2. Similar Products
        resp2 = self.client.get(reverse("recommendations:api_similar_products") + f"?product_id={self.book1.id}")
        self.assertEqual(resp2.status_code, status.HTTP_200_OK)

        # 3. Recommended for you
        resp3 = self.client.get(reverse("recommendations:api_recommended_for_you"))
        self.assertEqual(resp3.status_code, status.HTTP_200_OK)
