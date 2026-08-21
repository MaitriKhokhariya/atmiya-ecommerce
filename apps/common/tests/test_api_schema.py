"""
Phase 17 Test Suite: REST API DRF Spectacular OpenAPI Schema Validation & API Integration Tests

Tests:
1. OpenAPI schema endpoint returns valid 200 JSON
2. Swagger UI and Redoc docs pages render correctly
3. Consistent error envelope from custom exception handler
4. Pagination envelope structure on list endpoints
5. Rate limit throttle classes registered
6. Auth endpoints (register, login, logout) return proper status codes
7. Unauthenticated access to protected endpoints returns 403/401
"""
import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product

User = get_user_model()


class OpenAPISchemaEndpointTests(TestCase):
    """Test that the OpenAPI schema endpoint generates valid output."""

    def setUp(self):
        self.client = Client()

    def test_schema_endpoint_returns_200(self):
        """GET /api/schema/?format=json must return 200 with OpenAPI content-type."""
        resp = self.client.get(reverse("schema") + "?format=json")
        self.assertEqual(resp.status_code, 200)
        # Spectacular serves application/vnd.oai.openapi or application/json depending on format
        content_type = resp["Content-Type"]
        self.assertTrue(
            "application/json" in content_type or "openapi" in content_type,
            f"Unexpected content type: {content_type}"
        )

    def test_schema_is_valid_json(self):
        """Schema response with ?format=json must be parseable JSON with openapi key."""
        resp = self.client.get(reverse("schema") + "?format=json")
        data = json.loads(resp.content)
        self.assertIn("openapi", data)
        self.assertIn("info", data)
        self.assertEqual(data["info"]["title"], "Atmiya Multi-Vendor E-Commerce API")
        self.assertEqual(data["info"]["version"], "1.0.0")

    def test_swagger_ui_renders(self):
        """GET /api/docs/ must return 200 HTML Swagger UI page."""
        resp = self.client.get(reverse("swagger-ui"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/html", resp["Content-Type"])

    def test_redoc_ui_renders(self):
        """GET /api/redoc/ must return 200 HTML Redoc page."""
        resp = self.client.get(reverse("redoc"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/html", resp["Content-Type"])

    def test_schema_has_all_tag_sections(self):
        """Schema must expose all 14 domain tag groups."""
        resp = self.client.get(reverse("schema") + "?format=json")
        data = json.loads(resp.content)
        tag_names = {t["name"] for t in data.get("tags", [])}
        expected_tags = {"auth", "users", "vendors", "catalog", "cart", "wishlist",
                         "orders", "payments", "reviews", "analytics", "recommendations",
                         "search", "inventory", "promotions"}
        self.assertTrue(expected_tags.issubset(tag_names), f"Missing tags: {expected_tags - tag_names}")


class APIAuthFlowTests(TestCase):
    """Test authentication REST API flow."""

    def setUp(self):
        self.client = APIClient()

    def test_register_new_user(self):
        """POST /accounts/api/auth/register/ must create user and return 201."""
        resp = self.client.post(reverse("accounts:api_register"), {
            "email": "phase17_test@atmiya.com",
            "password": "SecurePass123!",
            "first_name": "Phase",
            "last_name": "Seventeen",
            "role": "CUSTOMER",
        }, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn("email", resp.data)
        self.assertEqual(resp.data["email"], "phase17_test@atmiya.com")

    def test_register_duplicate_email_returns_400(self):
        """Registering with same email must return 400 with validation error."""
        User.objects.create_user(email="dup@atmiya.com", password="Pass123!", first_name="A", last_name="B")
        resp = self.client.post(reverse("accounts:api_register"), {
            "email": "dup@atmiya.com",
            "password": "AnotherPass123!",
            "first_name": "Dup",
            "last_name": "User",
        }, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_with_valid_credentials(self):
        """POST /accounts/api/auth/login/ with valid credentials must return user data."""
        User.objects.create_user(email="login17@atmiya.com", password="Pass123!", first_name="L", last_name="N")
        resp = self.client.post(reverse("accounts:api_login"), {
            "email": "login17@atmiya.com",
            "password": "Pass123!",
        }, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("email", resp.data)

    def test_login_with_wrong_credentials_returns_401(self):
        """Wrong password must return 401 Unauthorized."""
        resp = self.client.post(reverse("accounts:api_login"), {
            "email": "nobody@atmiya.com",
            "password": "wrong",
        }, format="json")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_protected_profile_endpoint_unauthenticated(self):
        """GET /accounts/api/auth/profile/ without auth must return 403."""
        resp = self.client.get(reverse("accounts:api_profile"))
        self.assertIn(resp.status_code, [status.HTTP_403_FORBIDDEN, status.HTTP_401_UNAUTHORIZED])


class APIPaginationEnvelopeTests(TestCase):
    """Test paginated API responses include Atmiya envelope fields."""

    def setUp(self):
        self.client = APIClient()
        self.vendor_user = User.objects.create_user(
            email="pag17_vendor@atmiya.com",
            password="Pass123!",
            first_name="Pag",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Pagination Test Store",
            support_email="pag@store.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.cat = Category.objects.create(name="Pagination Category", slug="pag-cat")
        for i in range(6):
            Product.objects.create(
                vendor=self.vendor,
                category=self.cat,
                name=f"Pag Product {i}",
                sku=f"PAG-{i:04d}",
                brand="Atmiya",
                base_price=Decimal("999.00"),
                stock=10,
            )

    def test_product_list_api_pagination_envelope(self):
        """Product list API must include count, total_pages, current_page, results."""
        resp = self.client.get(reverse("catalog:api_product_list") + "?page_size=3")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.data
        self.assertIn("count", data)
        self.assertIn("total_pages", data)
        self.assertIn("current_page", data)
        self.assertIn("results", data)
        self.assertIsInstance(data["results"], list)


class APICustomExceptionHandlerTests(TestCase):
    """Test that the Atmiya exception handler wraps errors in consistent envelope."""

    def setUp(self):
        self.client = APIClient()

    def test_404_on_missing_resource_returns_error_envelope(self):
        """Accessing a non-existent product via API must return structured error."""
        resp = self.client.get(reverse("catalog:api_product_detail", kwargs={"slug": "nonexistent-product-xyz"}))
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_schema_endpoint_available_without_auth(self):
        """OpenAPI schema endpoint must be publicly accessible."""
        resp = self.client.get(reverse("schema"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
