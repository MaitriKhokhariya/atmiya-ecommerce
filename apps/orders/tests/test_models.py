from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.orders.models import Order, SubOrder, OrderItem

User = get_user_model()

class OrderModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="order_model_user@example.com",
            password="Password123!",
            first_name="Order",
            last_name="Tester",
        )
        self.vendor_user = User.objects.create_user(
            email="order_model_vendor@example.com",
            password="Password123!",
            first_name="Seller",
            last_name="One",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Order Model Store",
            support_email="vendor@orders.in",
            business_address="Delhi",
            commission_percentage=Decimal("10.00"),
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Home")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Ceramic Coffee Mug",
            sku="MUG-CRM-01",
            brand="Atmiya Home",
            description="Handmade ceramic mug",
            base_price=Decimal("499.00"),
            stock=50,
        )

    def test_order_and_suborder_creation(self):
        order = Order.objects.create(
            user=self.user,
            subtotal=Decimal("499.00"),
            grand_total=Decimal("499.00"),
            shipping_full_name="John Doe",
            shipping_phone="9876543210",
            shipping_street_address="123 MG Road",
            shipping_city="Bengaluru",
            shipping_state="Karnataka",
            shipping_postal_code="560001",
        )
        self.assertTrue(order.order_number.startswith("ATM-"))

        sub_order = SubOrder.objects.create(
            order=order,
            vendor=self.vendor,
            sub_order_number=f"{order.order_number}-V01",
            subtotal=Decimal("499.00"),
            total_amount=Decimal("499.00"),
            commission_rate=Decimal("10.00"),
            commission_amount=Decimal("49.90"),
            vendor_payout=Decimal("449.10"),
        )
        item = OrderItem.objects.create(
            sub_order=sub_order,
            product=self.product,
            product_name=self.product.name,
            sku=self.product.sku,
            unit_price=Decimal("499.00"),
            quantity=1,
            total_price=Decimal("499.00"),
        )

        self.assertEqual(order.total_items_count, 1)
        self.assertEqual(sub_order.items_count, 1)
        self.assertEqual(sub_order.vendor_payout, Decimal("449.10"))
