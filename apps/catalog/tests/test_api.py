from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product

User = get_user_model()

class CatalogAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="seller_api@example.com",
            password="Password123!",
            first_name="Anil",
            last_name="Agarwal",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.user,
            store_name="Agarwal Appliances",
            support_email="support@agarwal.in",
            business_address="Noida, UP",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Kitchen Appliances", slug="kitchen-appliances")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Smart Air Fryer 5.5L",
            sku="APPL-FRYER-55",
            brand="CookMaster",
            description="Digital Touchscreen Air Fryer with 8 presets",
            base_price=Decimal("7999.00"),
            discount_price=Decimal("5499.00"),
            stock=15,
        )

    def test_api_category_list(self):
        url = reverse("catalog:api_category_list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["name"], "Kitchen Appliances")

    def test_api_product_list(self):
        url = reverse("catalog:api_product_list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["name"], "Smart Air Fryer 5.5L")

    def test_api_product_detail(self):
        url = reverse("catalog:api_product_detail", kwargs={"slug": self.product.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["sku"], "APPL-FRYER-55")
        self.assertEqual(response.data["brand"], "CookMaster")
