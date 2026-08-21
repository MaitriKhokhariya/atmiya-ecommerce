from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User, Address

class AccountViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="testuser@example.com",
            password="TestPassword123!",
            first_name="Karan",
            last_name="Singh",
        )

    def test_login_view_get(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")

    def test_login_view_post_success(self):
        response = self.client.post(reverse("accounts:login"), {
            "email": "testuser@example.com",
            "password": "TestPassword123!",
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("accounts:profile"))

    def test_register_view_customer_post(self):
        response = self.client.post(reverse("accounts:register"), {
            "role": "customer",
            "first_name": "Deepak",
            "last_name": "Kumar",
            "email": "deepak@example.com",
            "phone_number": "9812345678",
            "password": "DeepakPassword123!",
            "confirm_password": "DeepakPassword123!",
            "terms": True,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="deepak@example.com").exists())

    def test_profile_view_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_profile_view_authenticated(self):
        self.client.login(email="testuser@example.com", password="TestPassword123!")
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/profile.html")
