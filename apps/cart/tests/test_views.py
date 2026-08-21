from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart

User = get_user_model()

class CartViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="cart_view_user@example.com",
            password="Password123!",
            first_name="View",
            last_name="User",
        )
        self.vendor_user = User.objects.create_user(
            email="cart_view_vendor@example.com",
            password="Password123!",
            first_name="View",
            last_name="Vendor",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Cart View Store",
            support_email="view@cart.in",
            business_address="Chennai",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Sports")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Yoga Mat 6mm Non-Slip",
            sku="YOGA-MAT-01",
            brand="Atmiya Fit",
            description="Eco friendly TPE material",
            base_price=Decimal("1299.00"),
            discount_price=Decimal("899.00"),
            stock=30,
        )

    def test_cart_detail_view(self):
        response = self.client.get(reverse("cart:cart_detail"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "cart/cart_detail.html")

    def test_add_to_cart_view(self):
        response = self.client.post(reverse("cart:cart_add"), {
            "product_id": self.product.id,
            "quantity": 2,
        })
        self.assertEqual(response.status_code, 302)
        cart = Cart.objects.first()
        self.assertIsNotNone(cart)
        self.assertEqual(cart.total_items_count, 2)
