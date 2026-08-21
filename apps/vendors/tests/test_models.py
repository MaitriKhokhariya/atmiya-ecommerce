from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor

User = get_user_model()

class VendorModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="seller@example.com",
            password="Password123!",
            first_name="Vikas",
            last_name="Jain",
            role=User.Role.VENDOR,
        )

    def test_vendor_slug_generation(self):
        vendor = Vendor.objects.create(
            user=self.user,
            store_name="TechZone Electronics",
            description="Leading gadgets store",
            support_email="support@techzone.in",
            business_address="12 Electronics City, Bengaluru",
        )
        self.assertEqual(vendor.slug, "techzone-electronics")
        self.assertFalse(vendor.is_live)  # Pending by default

    def test_duplicate_slug_handling(self):
        vendor1 = Vendor.objects.create(
            user=self.user,
            store_name="Royal Heritage!",
            support_email="support@royal1.in",
            business_address="Jaipur, Rajasthan",
        )
        user2 = User.objects.create_user(
            email="seller2@example.com",
            password="Password123!",
            first_name="Ravi",
            last_name="Singh",
        )
        vendor2 = Vendor.objects.create(
            user=user2,
            store_name="Royal Heritage?",
            support_email="support@royal2.in",
            business_address="Udaipur, Rajasthan",
        )
        self.assertEqual(vendor1.slug, "royal-heritage")
        self.assertEqual(vendor2.slug, "royal-heritage-1")
