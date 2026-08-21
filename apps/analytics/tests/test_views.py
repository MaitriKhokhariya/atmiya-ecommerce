from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()

class PlatformAnalyticsViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_superuser(
            email="platform_admin@example.com",
            password="Password123!",
            first_name="Super",
            last_name="Admin",
        )
        self.regular_user = User.objects.create_user(
            email="regular_buyer@example.com",
            password="Password123!",
            first_name="Regular",
            last_name="Customer",
        )

    def test_admin_dashboard_access_control(self):
        # 1. Non-admin denied
        self.client.login(email="regular_buyer@example.com", password="Password123!")
        resp = self.client.get(reverse("analytics:dashboard"))
        self.assertEqual(resp.status_code, 302)

        # 2. Superadmin permitted
        self.client.login(email="platform_admin@example.com", password="Password123!")
        resp = self.client.get(reverse("analytics:dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "analytics/dashboard.html")
        self.assertContains(resp, "Marketplace GMV & Platform Analytics")

    def test_csv_export_views(self):
        self.client.login(email="platform_admin@example.com", password="Password123!")

        resp1 = self.client.get(reverse("analytics:export_orders"))
        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(resp1["Content-Type"], "text/csv")

        resp2 = self.client.get(reverse("analytics:export_payouts"))
        self.assertEqual(resp2.status_code, 200)
        self.assertEqual(resp2["Content-Type"], "text/csv")
