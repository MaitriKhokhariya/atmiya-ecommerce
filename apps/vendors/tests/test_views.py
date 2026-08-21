from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.vendors.services import apply_for_vendor, approve_vendor

User = get_user_model()

class VendorViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="seller_view@example.com",
            password="Password123!",
            first_name="Harsh",
            last_name="Dave",
        )

    def test_vendor_apply_view_authenticated(self):
        self.client.login(email="seller_view@example.com", password="Password123!")
        response = self.client.get(reverse("vendors:apply"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "vendors/apply.html")

    def test_vendor_apply_submission(self):
        self.client.login(email="seller_view@example.com", password="Password123!")
        response = self.client.post(reverse("vendors:apply"), {
            "store_name": "Dave Electricals",
            "description": "Smart home appliances",
            "support_email": "care@daveelec.com",
            "business_address": "Surat, Gujarat",
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("vendors:status"))
        self.assertTrue(Vendor.objects.filter(store_name="Dave Electricals").exists())

    def test_public_store_list_and_detail(self):
        vendor = apply_for_vendor(
            user=self.user,
            store_name="Approved Fashion Hub",
            description="Ethnic & Western Wear",
            support_email="info@fashionhub.com",
            business_address="Indore, MP",
        )
        approve_vendor(vendor=vendor)

        # List
        list_resp = self.client.get(reverse("vendors:store_list"))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, "Approved Fashion Hub")

        # Detail
        detail_resp = self.client.get(reverse("vendors:store_detail", kwargs={"slug": vendor.slug}))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "Approved Fashion Hub")

    def test_vendor_dashboard_and_settings_views(self):
        vendor = apply_for_vendor(
            user=self.user,
            store_name="Dashboard Hub",
            description="Premium Accessories",
            support_email="info@dashhub.com",
            business_address="Pune, MH",
        )
        approve_vendor(vendor=vendor)
        self.client.login(email="seller_view@example.com", password="Password123!")

        # Dashboard View
        dash_resp = self.client.get(reverse("vendors:dashboard"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, "Dashboard Hub")

        # Settings GET
        set_resp = self.client.get(reverse("vendors:settings"))
        self.assertEqual(set_resp.status_code, 200)

        # Settings POST
        post_set_resp = self.client.post(reverse("vendors:settings"), {
            "description": "Updated accessories",
            "support_email": "updated@dashhub.com",
            "support_phone": "+919998887776",
            "business_address": "Pune, MH",
            "business_status": "ACTIVE",
        })
        self.assertEqual(post_set_resp.status_code, 302)
        vendor.refresh_from_db()
        self.assertEqual(vendor.description, "Updated accessories")

    def test_vendor_products_manage_create_and_toggle(self):
        from apps.catalog.models import Category, Product
        vendor = apply_for_vendor(
            user=self.user,
            store_name="Product Seller Store",
            description="Seller store",
            support_email="product@seller.com",
            business_address="Bangalore",
        )
        approve_vendor(vendor=vendor)
        cat = Category.objects.create(name="Apparel")
        self.client.login(email="seller_view@example.com", password="Password123!")

        # Products Manage View GET
        list_resp = self.client.get(reverse("vendors:products_manage"))
        self.assertEqual(list_resp.status_code, 200)

        # Product Create View POST
        create_resp = self.client.post(reverse("vendors:product_create"), {
            "name": "Men Cotton T-Shirt",
            "brand": "Atmiya Apparel",
            "sku": "TSH-COT-01",
            "description": "100% pure organic cotton",
            "base_price": "799.00",
            "stock": 50,
            "category_id": cat.id,
        })
        self.assertEqual(create_resp.status_code, 302)
        product = Product.objects.filter(vendor=vendor, sku="TSH-COT-01").first()
        self.assertIsNotNone(product)
        self.assertTrue(product.is_active)

        # Toggle Product Active
        toggle_resp = self.client.post(reverse("vendors:product_toggle", kwargs={"product_id": product.id}))
        self.assertEqual(toggle_resp.status_code, 302)
        product.refresh_from_db()
        self.assertFalse(product.is_active)
