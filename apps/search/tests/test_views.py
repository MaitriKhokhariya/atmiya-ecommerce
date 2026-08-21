from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.search.models import SearchQueryLog

User = get_user_model()

class SearchViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.vendor_user = User.objects.create_user(
            email="srch_view_vendor@example.com",
            password="Password123!",
            first_name="View",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="View Audio Store",
            support_email="view@store.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Smartphones")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Apple iPhone 15 Pro Max 256GB",
            sku="APL-IPH15",
            brand="Apple",
            description="Titanium smartphone with A17 Pro chip",
            base_price=Decimal("159900.00"),
            stock=10,
        )

    def test_search_results_view_and_query_logging(self):
        resp = self.client.get(reverse("search:results") + "?q=iPhone")
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, "search/results.html")
        self.assertContains(resp, "Apple iPhone 15 Pro Max")

        # Verify query was logged in SearchQueryLog
        log_entry = SearchQueryLog.objects.filter(query="iPhone").first()
        self.assertIsNotNone(log_entry)
        self.assertEqual(log_entry.results_count, 1)
