from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.wishlist.models import Wishlist, WishlistItem
from apps.wishlist.services import get_or_create_wishlist

User = get_user_model()


class WishlistAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="wishlist_api_user@example.com",
            password="Password123!",
            first_name="Wish",
            last_name="Tester",
        )
        self.vendor_user = User.objects.create_user(
            email="wishlist_vendor@example.com",
            password="Password123!",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Wishlist Vendor Store",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Gadgets")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Smart Watch Ultra",
            sku="SW-ULTRA-01",
            base_price=Decimal("4999.00"),
            stock=15,
        )

    def test_api_wishlist_lifecycle(self):
        self.client.force_authenticate(user=self.user)

        # 1. GET empty wishlist
        get_resp = self.client.get(reverse("wishlist:api_wishlist"))
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(get_resp.data["total_items"], 0)

        # 2. Add product to wishlist
        add_resp = self.client.post(reverse("wishlist:api_wishlist_add"), {
            "product_id": self.product.id
        })
        self.assertEqual(add_resp.status_code, 200)
        self.assertEqual(add_resp.data["total_items"], 1)

        # 3. Move item to cart
        move_resp = self.client.post(reverse("wishlist:api_wishlist_move_to_cart", kwargs={"product_id": self.product.id}))
        self.assertEqual(move_resp.status_code, 200)
        self.assertEqual(move_resp.data["total_items"], 0)

        # 4. Add again & Remove
        self.client.post(reverse("wishlist:api_wishlist_add"), {"product_id": self.product.id})
        del_resp = self.client.delete(reverse("wishlist:api_wishlist_remove", kwargs={"product_id": self.product.id}))
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(del_resp.data["total_items"], 0)

        # 5. Clear Wishlist
        self.client.post(reverse("wishlist:api_wishlist_add"), {"product_id": self.product.id})
        clear_resp = self.client.delete(reverse("wishlist:api_wishlist"))
        self.assertEqual(clear_resp.status_code, 200)
        self.assertIn("Wishlist cleared", clear_resp.data["message"])
