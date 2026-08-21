from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.wishlist.models import Wishlist

User = get_user_model()

class WishlistViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="wl_view_user@example.com",
            password="Password123!",
            first_name="Wish",
            last_name="Viewer",
        )
        self.vendor_user = User.objects.create_user(
            email="wl_view_vendor@example.com",
            password="Password123!",
            first_name="Wish",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Wish View Store",
            support_email="wlview@store.in",
            business_address="Kolkata",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Shoes")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Classic Canvas Sneakers",
            sku="SNK-CAN-01",
            brand="Atmiya Footwear",
            description="Comfortable daily sneakers",
            base_price=Decimal("1499.00"),
            stock=20,
        )

    def test_wishlist_view_and_actions(self):
        self.client.login(email="wl_view_user@example.com", password="Password123!")

        # 1. Add to wishlist
        response = self.client.post(reverse("wishlist:wishlist_add", kwargs={"product_id": self.product.id}))
        self.assertEqual(response.status_code, 302)

        # 2. View wishlist detail
        response = self.client.get(reverse("wishlist:wishlist_detail"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "wishlist/wishlist_detail.html")
        self.assertContains(response, "Classic Canvas Sneakers")

        # 3. Move to cart
        response = self.client.post(reverse("wishlist:wishlist_move_to_cart", kwargs={"product_id": self.product.id}))
        self.assertEqual(response.status_code, 302)
        wishlist = Wishlist.objects.get(user=self.user)
        self.assertEqual(wishlist.items.count(), 0)
