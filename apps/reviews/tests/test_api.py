from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.reviews.models import Review

User = get_user_model()

class ReviewAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="rev_api_user@example.com",
            password="Password123!",
            first_name="API",
            last_name="Reviewer",
        )
        self.vendor_user = User.objects.create_user(
            email="rev_api_vendor@example.com",
            password="Password123!",
            first_name="Seller",
            last_name="API",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="API Reviews Store",
            support_email="api@revstore.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Tech")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Smart LED Desk Lamp",
            sku="LMP-LED-01",
            brand="Atmiya Light",
            description="Eye care table lamp with touch controls",
            base_price=Decimal("1799.00"),
            stock=20,
        )

    def test_api_create_and_list_reviews(self):
        self.client.login(email="rev_api_user@example.com", password="Password123!")

        # 1. Post Review
        create_url = reverse("reviews:api_create_review")
        data = {
            "product_id": self.product.id,
            "rating": 5,
            "title": "Bright and easy on eyes",
            "comment": "Perfect color temperature modes for late night studying.",
        }
        resp = self.client.post(create_url, data)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["rating"], 5)

        # 2. List Product Reviews
        list_url = reverse("reviews:api_product_reviews", kwargs={"slug": self.product.slug})
        resp = self.client.get(list_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data["results"]), 1)
