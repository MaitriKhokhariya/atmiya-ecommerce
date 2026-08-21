from decimal import Decimal
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

User = get_user_model()

class PlatformAnalyticsAPITests(APITestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            email="api_admin@example.com",
            password="Password123!",
            first_name="API",
            last_name="Superadmin",
        )
        self.regular_user = User.objects.create_user(
            email="api_regular@example.com",
            password="Password123!",
            first_name="API",
            last_name="Customer",
        )

    def test_api_kpis_and_leaderboard_admin_permission(self):
        # Regular user 403 Forbidden
        self.client.login(email="api_regular@example.com", password="Password123!")
        resp = self.client.get(reverse("analytics:api_platform_kpis"))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

        # Admin user 200 OK
        self.client.login(email="api_admin@example.com", password="Password123!")
        resp = self.client.get(reverse("analytics:api_platform_kpis"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("gross_gmv", resp.data)
        self.assertIn("platform_commission", resp.data)

        # Leaderboard
        resp_board = self.client.get(reverse("analytics:api_vendor_leaderboard"))
        self.assertEqual(resp_board.status_code, status.HTTP_200_OK)
