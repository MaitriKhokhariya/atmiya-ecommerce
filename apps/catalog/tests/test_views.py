from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product

User = get_user_model()

class CatalogViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="seller_test@example.com",
            password="Password123!",
            first_name="Rishi",
            last_name="Kapoor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.user,
            store_name="Kapoor Fashions",
            support_email="care@kapoorfashion.in",
            business_address="Ludhiana, Punjab",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Apparel & Clothing", slug="apparel-clothing")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Classic Cotton Oxford Shirt",
            sku="SHIRT-OX-01",
            brand="Kapoor Heritage",
            description="100% Breathable cotton shirt",
            base_price=Decimal("1999.00"),
            discount_price=Decimal("1499.00"),
            is_active=True,
            is_featured=True,
            stock=25,
        )

    def test_home_view(self):
        response = self.client.get(reverse("catalog:home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/home.html")
        self.assertContains(response, "Classic Cotton Oxford Shirt")

    def test_product_list_view_and_filtering(self):
        response = self.client.get(reverse("catalog:product_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/product_list.html")
        self.assertContains(response, "Classic Cotton Oxford Shirt")

        # Filter by category
        filtered_resp = self.client.get(reverse("catalog:product_list") + "?category=apparel-clothing")
        self.assertEqual(filtered_resp.status_code, 200)
        self.assertContains(filtered_resp, "Classic Cotton Oxford Shirt")

    def test_product_detail_view(self):
        response = self.client.get(reverse("catalog:product_detail", kwargs={"slug": self.product.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalog/product_detail.html")
        self.assertContains(response, "Classic Cotton Oxford Shirt")
        self.assertContains(response, "Kapoor Fashions")
