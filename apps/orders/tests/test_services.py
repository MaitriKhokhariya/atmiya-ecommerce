from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.inventory.models import Inventory
from apps.orders.models import Order, SubOrder
from apps.orders.services import (
    create_order_from_cart,
    update_suborder_status,
    cancel_order,
    confirm_order_payment,
)

User = get_user_model()

class OrderServicesTests(TestCase):
    def setUp(self):
        # 1. Customer
        self.user = User.objects.create_user(
            email="order_svc_user@example.com",
            password="Password123!",
            first_name="Customer",
            last_name="Buyer",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="Customer Buyer",
            phone_number="9876543210",
            address_line_1="404 Tech Park",
            city="Pune",
            state="Maharashtra",
            postal_code="411001",
            is_default=True,
        )

        # 2. Vendor A (Electronics)
        self.vendor_user_a = User.objects.create_user(
            email="vendor_a@example.com",
            password="Password123!",
            first_name="Vendor",
            last_name="Alpha",
            role=User.Role.VENDOR,
        )
        self.vendor_a = Vendor.objects.create(
            user=self.vendor_user_a,
            store_name="Vendor Alpha Tech",
            support_email="alpha@vendor.in",
            business_address="Pune",
            commission_percentage=Decimal("10.00"),
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )

        # 3. Vendor B (Fashion)
        self.vendor_user_b = User.objects.create_user(
            email="vendor_b@example.com",
            password="Password123!",
            first_name="Vendor",
            last_name="Beta",
            role=User.Role.VENDOR,
        )
        self.vendor_b = Vendor.objects.create(
            user=self.vendor_user_b,
            store_name="Vendor Beta Apparel",
            support_email="beta@vendor.in",
            business_address="Mumbai",
            commission_percentage=Decimal("15.00"),
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )

        self.category_tech = Category.objects.create(name="Tech")
        self.category_apparel = Category.objects.create(name="Apparel")

        self.product_a = Product.objects.create(
            vendor=self.vendor_a,
            category=self.category_tech,
            name="Alpha Bluetooth Headphones",
            sku="ALPH-HP-01",
            brand="AlphaSound",
            description="Active noise cancelling",
            base_price=Decimal("2999.00"),
            stock=10,
        )
        self.product_b = Product.objects.create(
            vendor=self.vendor_b,
            category=self.category_apparel,
            name="Beta Linen Casual Shirt",
            sku="BETA-SH-01",
            brand="BetaWear",
            description="Breathable cotton linen",
            base_price=Decimal("1499.00"),
            stock=15,
        )

        # Cart with items from both vendors
        self.cart = Cart.objects.create(user=self.user)
        add_item_to_cart(cart=self.cart, product=self.product_a, quantity=1)
        add_item_to_cart(cart=self.cart, product=self.product_b, quantity=2)

    def test_multi_vendor_order_splitting_and_inventory_reservation(self):
        # Initial inventories
        inv_a = Inventory.objects.get(product=self.product_a)
        inv_b = Inventory.objects.get(product=self.product_b)
        self.assertEqual(inv_a.quantity_available, 10)
        self.assertEqual(inv_b.quantity_available, 15)

        # Place Order
        order = create_order_from_cart(
            user=self.user,
            cart=self.cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.COD,
        )

        # Verify parent order
        self.assertEqual(order.sub_orders.count(), 2) # Splitted into 2 sub-orders!
        self.assertEqual(self.cart.items.count(), 0) # Cart emptied!

        # Verify stock reservation
        inv_a.refresh_from_db()
        inv_b.refresh_from_db()
        self.assertEqual(inv_a.quantity_available, 9)
        self.assertEqual(inv_a.quantity_reserved, 1)
        self.assertEqual(inv_b.quantity_available, 13)
        self.assertEqual(inv_b.quantity_reserved, 2)

        # Verify vendor commissions
        sub_a = order.sub_orders.get(vendor=self.vendor_a)
        sub_b = order.sub_orders.get(vendor=self.vendor_b)

        # Sub A: 1 * 2999 = 2999, 10% commission = 299.90, payout = 2699.10
        self.assertEqual(sub_a.total_amount, Decimal("2999.00"))
        self.assertEqual(sub_a.commission_amount, Decimal("299.90"))
        self.assertEqual(sub_a.vendor_payout, Decimal("2699.10"))

        # Sub B: 2 * 1499 = 2998, 15% commission = 449.70, payout = 2548.30
        self.assertEqual(sub_b.total_amount, Decimal("2998.00"))
        self.assertEqual(sub_b.commission_amount, Decimal("449.70"))
        self.assertEqual(sub_b.vendor_payout, Decimal("2548.30"))

    def test_vendor_fulfillment_status_progression(self):
        order = create_order_from_cart(
            user=self.user,
            cart=self.cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.COD,
        )
        sub_a = order.sub_orders.get(vendor=self.vendor_a)

        # Update to Shipped
        update_suborder_status(
            sub_order_id=sub_a.id,
            new_status=SubOrder.SubOrderStatus.SHIPPED,
            changed_by=self.vendor_user_a,
            tracking_number="BLU-1001",
            courier_partner="BlueDart",
        )
        sub_a.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(sub_a.status, SubOrder.SubOrderStatus.SHIPPED)
        self.assertEqual(order.status, Order.OrderStatus.PARTIALLY_SHIPPED)

    def test_order_cancellation_releases_inventory(self):
        inv_a = Inventory.objects.get(product=self.product_a)
        order = create_order_from_cart(
            user=self.user,
            cart=self.cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.COD,
        )
        inv_a.refresh_from_db()
        self.assertEqual(inv_a.quantity_available, 9)
        self.assertEqual(inv_a.quantity_reserved, 1)

        # Cancel
        cancel_order(order=order, cancelled_by=self.user, reason="Customer changed mind")
        inv_a.refresh_from_db()
        self.assertEqual(inv_a.quantity_available, 10) # Restored!
        self.assertEqual(inv_a.quantity_reserved, 0)
