from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.wishlist.models import Wishlist
from apps.wishlist.services import (
    get_or_create_wishlist,
    add_to_wishlist,
    remove_from_wishlist,
    move_wishlist_item_to_cart,
    clear_wishlist,
)

User = get_user_model()

class WishlistServicesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="wl_svc_user@example.com",
            password="Password123!",
            first_name="Wish",
            last_name="Service",
        )
        self.vendor_user = User.objects.create_user(
            email="wl_svc_vendor@example.com",
            password="Password123!",
            first_name="Seller",
            last_name="Pro",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="WL Store",
            support_email="wlsvc@store.in",
            business_address="Jaipur",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Clothing")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Organic Cotton Hoodie",
            sku="HD-ORG-01",
            brand="Pure Wear",
            description="Ultra soft cotton hoodie",
            base_price=Decimal("1999.00"),
            stock=15,
        )

    def test_wishlist_add_and_duplicate_prevention(self):
        item1 = add_to_wishlist(user=self.user, product=self.product)
        item2 = add_to_wishlist(user=self.user, product=self.product)
        self.assertEqual(item1.id, item2.id)

        wishlist = get_or_create_wishlist(user=self.user)
        self.assertEqual(wishlist.items.count(), 1)

    def test_move_wishlist_item_to_cart(self):
        add_to_wishlist(user=self.user, product=self.product)
        move_wishlist_item_to_cart(user=self.user, product_id=self.product.id)

        wishlist = get_or_create_wishlist(user=self.user)
        self.assertEqual(wishlist.items.count(), 0)

        cart = Cart.objects.get(user=self.user)
        self.assertEqual(cart.items.count(), 1)
        self.assertEqual(cart.items.first().product, self.product)
