from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product, ProductVariant

User = get_user_model()

class CatalogModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="seller_catalog@example.com",
            password="Password123!",
            first_name="Karan",
            last_name="Malhotra",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.user,
            store_name="Malhotra Electronics",
            support_email="support@malhotra.in",
            business_address="Chandigarh",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.parent_cat = Category.objects.create(name="Electronics", icon="bi-laptop")
        self.sub_cat = Category.objects.create(name="Laptops", parent=self.parent_cat)

    def test_category_hierarchy_and_slug(self):
        self.assertEqual(self.parent_cat.slug, "electronics")
        self.assertTrue(self.parent_cat.is_root)
        self.assertFalse(self.sub_cat.is_root)
        self.assertEqual(str(self.sub_cat), "Electronics > Laptops")

    def test_product_pricing_properties(self):
        product = Product.objects.create(
            vendor=self.vendor,
            category=self.sub_cat,
            name="Dell XPS 15 Laptop",
            sku="DELL-XPS-15",
            brand="Dell",
            description="Intel Core i9, 32GB RAM, 1TB SSD",
            base_price=Decimal("180000.00"),
            discount_price=Decimal("162000.00"),
            stock=10,
        )
        self.assertEqual(product.effective_price, Decimal("162000.00"))
        self.assertEqual(product.discount_percentage, 10)
        self.assertTrue(product.is_in_stock)

    def test_product_variants(self):
        product = Product.objects.create(
            vendor=self.vendor,
            category=self.sub_cat,
            name="Apple iPhone 15 Pro",
            sku="APPL-IP15P",
            brand="Apple",
            description="Titanium design, A17 Pro chip",
            base_price=Decimal("134900.00"),
            has_variants=True,
        )
        v1 = ProductVariant.objects.create(
            product=product,
            name="128GB / Natural Titanium",
            sku="APPL-IP15P-128-NAT",
            price=Decimal("134900.00"),
            discount_price=Decimal("129900.00"),
            stock=5,
        )
        v2 = ProductVariant.objects.create(
            product=product,
            name="256GB / Natural Titanium",
            sku="APPL-IP15P-256-NAT",
            price=Decimal("144900.00"),
            stock=0,
        )
        self.assertTrue(product.is_in_stock)
        self.assertEqual(v1.effective_price, Decimal("129900.00"))
        self.assertEqual(v2.effective_price, Decimal("144900.00"))
