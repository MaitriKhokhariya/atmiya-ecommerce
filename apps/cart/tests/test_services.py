from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import (
    get_or_create_cart,
    add_item_to_cart,
    update_cart_item_quantity,
    remove_item_from_cart,
    clear_cart,
    merge_session_cart_to_user,
)

User = get_user_model()

class CartServicesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="service_cart_user@example.com",
            password="Password123!",
            first_name="Service",
            last_name="User",
        )
        self.vendor_user = User.objects.create_user(
            email="service_cart_vendor@example.com",
            password="Password123!",
            first_name="Store",
            last_name="Owner",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Service Cart Store",
            support_email="svc@cart.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Accessories")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Laptop Sleeve 15-inch",
            sku="SLV-15-GRY",
            brand="Atmiya Gear",
            description="Water resistant protective sleeve",
            base_price=Decimal("999.00"),
            discount_price=Decimal("799.00"),
            stock=15,
        )

    def test_add_and_update_cart_services(self):
        cart = get_or_create_cart(user=self.user)
        item = add_item_to_cart(cart=cart, product=self.product, quantity=1)
        self.assertEqual(item.quantity, 1)

        # Increment quantity
        add_item_to_cart(cart=cart, product=self.product, quantity=2)
        item.refresh_from_db()
        self.assertEqual(item.quantity, 3)

        # Update quantity
        update_cart_item_quantity(cart=cart, item_id=item.id, quantity=5)
        item.refresh_from_db()
        self.assertEqual(item.quantity, 5)

        # Remove item
        remove_item_from_cart(cart=cart, item_id=item.id)
        self.assertEqual(cart.items.count(), 0)

    def test_merge_guest_cart_on_login(self):
        # Guest cart with session
        guest_cart = get_or_create_cart(session_key="guest_session_12345")
        add_item_to_cart(cart=guest_cart, product=self.product, quantity=2)

        # Merge on login
        merged_cart = merge_session_cart_to_user(user=self.user, session_key="guest_session_12345")
        self.assertEqual(merged_cart.user, self.user)
        self.assertEqual(merged_cart.items.count(), 1)
        self.assertEqual(merged_cart.items.first().quantity, 2)
        self.assertFalse(Cart.objects.filter(session_key="guest_session_12345").exists())
