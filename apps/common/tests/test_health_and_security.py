import json
from django.test import TestCase, Client, RequestFactory
from django.urls import reverse
from django.core.cache import cache
from django.http import HttpResponse

from apps.common.views import (
    HealthCheckView,
    custom_bad_request,
    custom_permission_denied,
    custom_page_not_found,
    custom_server_error,
)
from apps.common.middleware import (
    RequestIDMiddleware,
    SecurityHeadersMiddleware,
    RequestTimingMiddleware,
)


class HealthAndSecurityTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()

    def test_health_check_endpoint(self):
        resp = self.client.get(reverse("health_check"))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("database", data["components"])
        self.assertEqual(data["components"]["database"]["status"], "up")
        self.assertIn("cache", data["components"])
        self.assertEqual(data["components"]["cache"]["status"], "up")

    def test_api_health_check_endpoint(self):
        resp = self.client.get(reverse("api_health_check"))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "healthy")

    def test_middleware_request_id_and_security_headers(self):
        resp = self.client.get(reverse("health_check"))
        self.assertEqual(resp.status_code, 200)
        
        # Verify Request-ID header
        self.assertIn("X-Request-ID", resp)
        self.assertTrue(len(resp["X-Request-ID"]) > 10)

        # Verify Response-Time header
        self.assertIn("X-Response-Time", resp)
        self.assertTrue(resp["X-Response-Time"].endswith("ms"))

        # Verify Security headers
        self.assertEqual(resp["X-Content-Type-Options"], "nosniff")
        self.assertEqual(resp["Referrer-Policy"], "strict-origin-when-cross-origin")
        self.assertIn("geolocation=()", resp["Permissions-Policy"])
        self.assertEqual(resp["X-XSS-Protection"], "1; mode=block")

    def test_custom_error_handlers_html(self):
        # 400
        req400 = self.factory.get("/some-bad-url/")
        res400 = custom_bad_request(req400)
        self.assertEqual(res400.status_code, 400)

        # 403
        req403 = self.factory.get("/forbidden-url/")
        res403 = custom_permission_denied(req403)
        self.assertEqual(res403.status_code, 403)

        # 404
        req404 = self.factory.get("/non-existent-page/")
        res404 = custom_page_not_found(req404)
        self.assertEqual(res404.status_code, 404)

        # 500
        req500 = self.factory.get("/server-error-page/")
        res500 = custom_server_error(req500)
        self.assertEqual(res500.status_code, 500)

    def test_custom_error_handlers_api_json(self):
        # API 400
        req400 = self.factory.get("/api/v1/bad-req/")
        res400 = custom_bad_request(req400)
        self.assertEqual(res400.status_code, 400)
        self.assertEqual(res400["Content-Type"], "application/json")

        # API 403
        req403 = self.factory.get("/api/v1/forbidden/")
        res403 = custom_permission_denied(req403)
        self.assertEqual(res403.status_code, 403)
        self.assertEqual(res403["Content-Type"], "application/json")

        # API 404
        req404 = self.factory.get("/api/v1/unknown-endpoint/")
        res404 = custom_page_not_found(req404)
        self.assertEqual(res404.status_code, 404)
        self.assertEqual(res404["Content-Type"], "application/json")

        # API 500
        req500 = self.factory.get("/api/v1/server-crash/")
        res500 = custom_server_error(req500)
        self.assertEqual(res500.status_code, 500)
        self.assertEqual(res500["Content-Type"], "application/json")
