from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.search.models import SearchQueryLog
from apps.search.selectors import (
    search_products,
    get_search_autocomplete,
    get_trending_search_queries,
    get_search_facets,
)

User = get_user_model()

class SearchSelectorsTests(TestCase):
    def setUp(self):
        self.vendor_user = User.objects.create_user(
            email="search_vendor@example.com",
            password="Password123!",
            first_name="Search",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Search Audio Store",
            support_email="search@store.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.cat_audio = Category.objects.create(name="Audio & Headphones", slug="audio-headphones")
        self.cat_pc = Category.objects.create(name="PC Accessories", slug="pc-accessories")

        self.p1 = Product.objects.create(
            vendor=self.vendor,
            category=self.cat_audio,
            name="Sony WH-1000XM5 Wireless Headphones",
            sku="SNY-XM5",
            brand="Sony",
            description="Industry leading noise cancellation bluetooth headphones",
            base_price=Decimal("29990.00"),
            discount_price=Decimal("26990.00"),
            stock=15,
        )
        self.p2 = Product.objects.create(
            vendor=self.vendor,
            category=self.cat_pc,
            name="Sony DualSense Wireless Controller",
            sku="SNY-DS5",
            brand="Sony",
            description="PlayStation 5 wireless gaming controller",
            base_price=Decimal("5990.00"),
            stock=20,
        )
        self.p3 = Product.objects.create(
            vendor=self.vendor,
            category=self.cat_audio,
            name="Bose QuietComfort 45 Headphones",
            sku="BSE-QC45",
            brand="Bose",
            description="High fidelity wireless noise cancelling headphones",
            base_price=Decimal("24990.00"),
            stock=10,
        )

    def test_multi_attribute_search_and_relevance_ranking(self):
        # 1. Search "Sony" -> returns 2 items
        results_sony = search_products(query="Sony")
        self.assertEqual(results_sony.count(), 2)

        # 2. Search "Headphones" with brand filter "Sony" -> returns 1 item
        results_filtered = search_products(query="Headphones", brand="Sony")
        self.assertEqual(results_filtered.count(), 1)
        self.assertEqual(results_filtered.first().id, self.p1.id)

    def test_search_autocomplete(self):
        data = get_search_autocomplete(query="Sony")
        self.assertEqual(len(data["products"]), 2)
        self.assertEqual(data["brands"], ["Sony"])

    def test_search_facets(self):
        facets = get_search_facets(query="Sony")
        cat_names = [c["category__name"] for c in facets["categories"]]
        self.assertIn("Audio & Headphones", cat_names)
        self.assertIn("PC Accessories", cat_names)
