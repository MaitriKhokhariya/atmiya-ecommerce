from django.test import TestCase
from django.core.exceptions import ValidationError
from apps.accounts.models import User, Address
from apps.accounts.services import (
    register_user,
    update_user_profile,
    create_user_address,
    update_user_address,
    delete_user_address,
    set_default_address,
)

class AccountServicesTests(TestCase):
    def test_register_user_service_success(self):
        user = register_user(
            email="service.user@example.com",
            password="SecurePassword2026!",
            first_name="Rohan",
            last_name="Gupta",
            role=User.Role.CUSTOMER,
            phone_number="9876543210",
        )
        self.assertIsNotNone(user.id)
        self.assertEqual(user.email, "service.user@example.com")
        self.assertEqual(user.first_name, "Rohan")

    def test_register_duplicate_email_raises_validation_error(self):
        register_user(
            email="duplicate@example.com",
            password="Password123!",
            first_name="First",
            last_name="User",
        )
        with self.assertRaises(ValidationError):
            register_user(
                email="DUPLICATE@example.com",
                password="AnotherPassword123!",
                first_name="Second",
                last_name="User",
            )

    def test_address_management_services(self):
        user = register_user(
            email="address.tester@example.com",
            password="Password123!",
            first_name="Neha",
            last_name="Mehta",
        )
        # Create address
        address1 = create_user_address(
            user=user,
            full_name="Neha Mehta",
            phone_number="9123456780",
            address_line_1="Building A, Flat 302",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400001",
        )
        self.assertTrue(address1.is_default)

        # Update address
        updated_address = update_user_address(
            address=address1,
            full_name="Neha M. Mehta",
            phone_number="9123456780",
            address_line_1="Building B, Flat 501",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400002",
        )
        self.assertEqual(updated_address.full_name, "Neha M. Mehta")
        self.assertEqual(updated_address.postal_code, "400002")
