from decimal import Decimal
from django.test import TestCase
from django.core.cache import cache
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.catalog.selectors import get_featured_products, get_root_categories, get_product_by_slug
from apps.common.caching import (
    get_or_set_cache,
    invalidate_cache_keys,
    cache_key_homepage,
    cache_key_categories_tree,
    cache_key_product_detail,
)

User = get_user_model()

class CachingAndInvalidationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.vendor_user = User.objects.create_user(
            email="cache_vendor@example.com",
            password="Password123!",
            first_name="Cache",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Cache Test Store",
            support_email="cache@store.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Cache Category")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Cache Test Wireless Mouse",
            sku="MOU-CAC-01",
            brand="Atmiya Tech",
            description="Cached wireless optical mouse",
            base_price=Decimal("999.00"),
            stock=50,
            is_featured=True,
            is_active=True,
        )

    def tearDown(self):
        cache.clear()

    def test_get_or_set_cache_and_smart_invalidation(self):
        # 1. Fetch categories -> fills cache
        categories_initial = get_root_categories()
        self.assertEqual(len(categories_initial), 1)

        # Cache key should now exist
        cached_data = cache.get(cache_key_categories_tree())
        self.assertIsNotNone(cached_data)

        # 2. Update category -> post_save signal should automatically invalidate cache
        self.category.name = "Updated Cache Category"
        self.category.save()

        # Cache key should now be cleared
        invalidated_data = cache.get(cache_key_categories_tree())
        self.assertIsNone(invalidated_data)

    def test_product_detail_caching_and_invalidation(self):
        # 1. Read product -> fills cache
        prod = get_product_by_slug(self.product.slug)
        self.assertIsNotNone(prod)

        key = cache_key_product_detail(self.product.slug)
        self.assertIsNotNone(cache.get(key))

        # 2. Update product price -> post_save signal clears cache
        self.product.base_price = Decimal("899.00")
        self.product.save()

        self.assertIsNone(cache.get(key))
