from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.vendors.services import (
    apply_for_vendor,
    approve_vendor,
    reject_vendor,
    suspend_vendor,
    reactivate_vendor,
)

User = get_user_model()

class VendorServicesTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="shopper@example.com",
            password="Password123!",
            first_name="Pooja",
            last_name="Shah",
            role=User.Role.CUSTOMER,
        )

    def test_apply_for_vendor_upgrades_role_and_creates_pending_store(self):
        vendor = apply_for_vendor(
            user=self.customer,
            store_name="Pooja Handicrafts",
            description="Authentic handmade items",
            support_email="pooja@handicrafts.in",
            business_address="Bapunagar, Ahmedabad",
        )
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.role, User.Role.VENDOR)
        self.assertEqual(vendor.approval_status, Vendor.ApprovalStatus.PENDING)
        self.assertFalse(vendor.is_live)

    def test_approve_and_suspend_workflow(self):
        vendor = apply_for_vendor(
            user=self.customer,
            store_name="Speedy Auto Parts",
            description="Car & bike spares",
            support_email="support@speedy.in",
            business_address="Delhi Gate, New Delhi",
        )
        # Approve
        approve_vendor(vendor=vendor)
        vendor.refresh_from_db()
        self.assertEqual(vendor.approval_status, Vendor.ApprovalStatus.APPROVED)
        self.assertTrue(vendor.is_live)
        self.assertIsNotNone(vendor.approved_at)

        # Suspend
        suspend_vendor(vendor=vendor, reason="Policy violation")
        vendor.refresh_from_db()
        self.assertEqual(vendor.business_status, Vendor.BusinessStatus.SUSPENDED)
        self.assertFalse(vendor.is_live)

        # Reactivate
        reactivate_vendor(vendor=vendor)
        vendor.refresh_from_db()
        self.assertEqual(vendor.business_status, Vendor.BusinessStatus.ACTIVE)
        self.assertTrue(vendor.is_live)
