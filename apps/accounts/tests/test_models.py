from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address

User = get_user_model()

class UserModelTests(TestCase):
    def test_create_customer_user(self):
        user = User.objects.create_user(
            email="customer@example.com",
            password="StrongPassword123!",
            first_name="Priya",
            last_name="Sharma",
        )
        self.assertEqual(user.email, "customer@example.com")
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertTrue(user.is_customer)
        self.assertFalse(user.is_vendor)
        self.assertFalse(user.is_staff)
        self.assertTrue(user.check_password("StrongPassword123!"))

    def test_create_vendor_user(self):
        user = User.objects.create_user(
            email="vendor@example.com",
            password="VendorPassword123!",
            first_name="Rahul",
            last_name="Verma",
            role=User.Role.VENDOR,
        )
        self.assertEqual(user.role, User.Role.VENDOR)
        self.assertTrue(user.is_vendor)

    def test_create_superuser(self):
        admin_user = User.objects.create_superuser(
            email="admin@atmiya.com",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="Super",
        )
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)
        self.assertEqual(admin_user.role, User.Role.ADMIN)

    def test_user_email_must_be_set(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="SomePassword123!")


class AddressModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="shopper@example.com",
            password="Password123!",
            first_name="Aarav",
            last_name="Patel",
        )

    def test_first_address_automatically_becomes_default(self):
        addr1 = Address.objects.create(
            user=self.user,
            full_name="Aarav Patel",
            phone_number="9876543210",
            address_line_1="101 Lotus Residency",
            city="Ahmedabad",
            state="Gujarat",
            postal_code="380015",
            address_type=Address.AddressType.SHIPPING,
            is_default=False,
        )
        self.assertTrue(addr1.is_default)

    def test_setting_new_default_unsets_previous_default(self):
        addr1 = Address.objects.create(
            user=self.user,
            full_name="Aarav Patel Home",
            phone_number="9876543210",
            address_line_1="101 Lotus Residency",
            city="Ahmedabad",
            state="Gujarat",
            postal_code="380015",
            address_type=Address.AddressType.SHIPPING,
        )
        addr2 = Address.objects.create(
            user=self.user,
            full_name="Aarav Patel Office",
            phone_number="9876543210",
            address_line_1="404 Tech Park",
            city="Gandhinagar",
            state="Gujarat",
            postal_code="382010",
            address_type=Address.AddressType.SHIPPING,
            is_default=True,
        )
        addr1.refresh_from_db()
        self.assertFalse(addr1.is_default)
        self.assertTrue(addr2.is_default)
