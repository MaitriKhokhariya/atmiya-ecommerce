from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart, CartItem

User = get_user_model()

class CartModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="cart_user@example.com",
            password="Password123!",
            first_name="Cart",
            last_name="Owner",
        )
        self.vendor_user = User.objects.create_user(
            email="cart_vendor@example.com",
            password="Password123!",
            first_name="Cart",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Cart Test Store",
            support_email="cart@test.in",
            business_address="Mumbai",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Tech")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Mechanical Keyboard",
            sku="KB-RGB-01",
            brand="Keychron",
            description="RGB Hot swappable",
            base_price=Decimal("4999.00"),
            discount_price=Decimal("3999.00"),
            stock=20,
        )

    def test_cart_item_totals_and_savings(self):
        cart = Cart.objects.create(user=self.user)
        item = CartItem.objects.create(cart=cart, product=self.product, quantity=2)

        self.assertEqual(item.unit_price, Decimal("3999.00"))
        self.assertEqual(item.total_price, Decimal("7998.00"))
        self.assertEqual(item.savings, Decimal("2000.00"))
        self.assertEqual(cart.total_items_count, 2)
        self.assertEqual(cart.subtotal, Decimal("9998.00"))
        self.assertEqual(cart.discount_total, Decimal("2000.00"))
        self.assertEqual(cart.items_total, Decimal("7998.00"))
        self.assertEqual(cart.shipping_total, Decimal("0.00")) # Free above 499
