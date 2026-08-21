from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.vendors.services import apply_for_vendor, approve_vendor

User = get_user_model()

class VendorAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="api_seller@example.com",
            password="ApiPassword123!",
            first_name="Kavita",
            last_name="Reddy",
        )

    def test_api_apply_vendor(self):
        self.client.login(email="api_seller@example.com", password="ApiPassword123!")
        url = reverse("vendors:api_vendor_apply")
        data = {
            "store_name": "Reddy Organic Farms",
            "description": "Direct from farm natural spices",
            "support_email": "hello@reddyfarms.com",
            "business_address": "Guntur, Andhra Pradesh",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["store_name"], "Reddy Organic Farms")
        self.assertEqual(response.data["approval_status"], "PENDING")

    def test_api_list_and_detail(self):
        vendor = apply_for_vendor(
            user=self.user,
            store_name="Reddy Spices Live",
            description="Pure spices",
            support_email="live@reddyfarms.com",
            business_address="Guntur, AP",
        )
        approve_vendor(vendor=vendor)

        # List
        list_url = reverse("vendors:api_vendor_list")
        list_resp = self.client.get(list_url)
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_resp.data["results"]), 1)

        # Detail
        detail_url = reverse("vendors:api_vendor_detail", kwargs={"slug": vendor.slug})
        detail_resp = self.client.get(detail_url)
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_resp.data["store_name"], "Reddy Spices Live")
