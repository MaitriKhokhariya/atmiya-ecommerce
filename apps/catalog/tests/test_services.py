from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.catalog.services import (
    create_product,
    update_product,
    create_product_variant,
    delete_product,
)

User = get_user_model()

class CatalogServicesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="seller_service@example.com",
            password="Password123!",
            first_name="Meera",
            last_name="Nair",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.user,
            store_name="Nair Spices",
            support_email="care@nairspices.in",
            business_address="Kochi, Kerala",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Grocery & Gourmet Foods")

    def test_create_product_service(self):
        product = create_product(
            vendor=self.vendor,
            category=self.category,
            name="Organic Malabar Black Pepper 250g",
            sku="SPICE-PEPPER-250G",
            brand="Nair Organics",
            description="Pure sun-dried organic black peppercorns",
            base_price=Decimal("450.00"),
            discount_price=Decimal("399.00"),
            stock=50,
        )
        self.assertEqual(product.name, "Organic Malabar Black Pepper 250g")
        self.assertEqual(product.slug, "organic-malabar-black-pepper-250g")

    def test_invalid_discount_price_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            create_product(
                vendor=self.vendor,
                category=self.category,
                name="Cardamom 100g",
                sku="SPICE-CARD-100",
                brand="Nair Organics",
                description="Green cardamom",
                base_price=Decimal("500.00"),
                discount_price=Decimal("600.00"),  # Invalid: greater than base price
            )

    def test_create_variant_service(self):
        product = create_product(
            vendor=self.vendor,
            category=self.category,
            name="Kerala Organic Coconut Oil",
            sku="OIL-COCO",
            brand="Nair Organics",
            description="Cold-pressed virgin coconut oil",
            base_price=Decimal("300.00"),
            has_variants=True,
        )
        variant = create_product_variant(
            product=product,
            name="500ml Bottle",
            sku="OIL-COCO-500ML",
            price=Decimal("300.00"),
            discount_price=Decimal("275.00"),
            stock=30,
        )
        self.assertEqual(variant.sku, "OIL-COCO-500ML")
        self.assertTrue(product.has_variants)
