from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.wishlist.models import Wishlist, WishlistItem

User = get_user_model()

class WishlistModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="wishlist_user@example.com",
            password="Password123!",
            first_name="Wishlist",
            last_name="Owner",
        )
        self.vendor_user = User.objects.create_user(
            email="wishlist_vendor@example.com",
            password="Password123!",
            first_name="Store",
            last_name="Owner",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Wishlist Store",
            support_email="wl@store.in",
            business_address="Ahmedabad",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Books")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Clean Code in Python",
            sku="BOOK-PY-01",
            brand="Atmiya Press",
            description="Software craftsmanship book",
            base_price=Decimal("799.00"),
            stock=10,
        )

    def test_wishlist_creation_and_item_count(self):
        wishlist = Wishlist.objects.create(user=self.user)
        WishlistItem.objects.create(wishlist=wishlist, product=self.product)
        self.assertEqual(wishlist.total_items, 1)
        self.assertEqual(str(wishlist), "Wishlist for wishlist_user@example.com")
