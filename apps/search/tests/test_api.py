from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product

User = get_user_model()

class SearchAPITests(APITestCase):
    def setUp(self):
        self.vendor_user = User.objects.create_user(
            email="srch_api_vendor@example.com",
            password="Password123!",
            first_name="API",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="API Tech Store",
            support_email="apitech@store.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Monitors")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="LG UltraGear 27-inch 144Hz Gaming Monitor",
            sku="LG-MN-27",
            brand="LG",
            base_price=Decimal("24999.00"),
            stock=12,
        )

    def test_autocomplete_and_trending_api_endpoints(self):
        # 1. Autocomplete
        resp_ac = self.client.get(reverse("search:api_autocomplete") + "?q=UltraGear")
        self.assertEqual(resp_ac.status_code, status.HTTP_200_OK)
        self.assertIn("products", resp_ac.data)
        self.assertEqual(len(resp_ac.data["products"]), 1)

        # 2. Trending
        resp_trend = self.client.get(reverse("search:api_trending"))
        self.assertEqual(resp_trend.status_code, status.HTTP_200_OK)
        self.assertIn("trending", resp_trend.data)
