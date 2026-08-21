from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.orders.models import Order
from apps.orders.services import create_order_from_cart
from apps.recommendations.models import ProductCoOccurrence
from apps.recommendations.selectors import get_frequently_bought_together

User = get_user_model()

class CoOccurrenceRecommendationsTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email="recs_customer@example.com",
            password="Password123!",
            first_name="Recs",
            last_name="Shopper",
        )
        self.address = Address.objects.create(
            user=self.customer,
            full_name="Recs Shopper",
            phone_number="9876543210",
            address_line_1="202 AI Hub",
            city="Hyderabad",
            state="Telangana",
            postal_code="500081",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="recs_seller@example.com",
            password="Password123!",
            first_name="Smart",
            last_name="Seller",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Smart Gadgets Store",
            support_email="smart@store.in",
            business_address="Hyderabad",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Audio")

        # 2 Products often bought together
        self.headphones = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Wireless ANC Headphones",
            sku="AUD-HD-01",
            brand="Atmiya Sound",
            description="Active noise cancelling headphones",
            base_price=Decimal("4999.00"),
            stock=25,
        )
        self.stand = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Aluminum Headphone Stand",
            sku="AUD-ST-01",
            brand="Atmiya Sound",
            description="Sleek aluminum desktop stand",
            base_price=Decimal("999.00"),
            stock=50,
        )

    def test_co_occurrence_creation_on_order_and_recommendation(self):
        # 1. Place order containing both products
        cart = Cart.objects.create(user=self.customer)
        add_item_to_cart(cart=cart, product=self.headphones, quantity=1)
        add_item_to_cart(cart=cart, product=self.stand, quantity=1)

        order = create_order_from_cart(
            user=self.customer,
            cart=cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.COD,
        )

        # 2. Verify ProductCoOccurrence was automatically generated
        co_pair = ProductCoOccurrence.objects.filter(product_a=self.headphones, product_b=self.stand).first()
        self.assertIsNotNone(co_pair)
        self.assertEqual(co_pair.score, 1)

        # 3. Verify get_frequently_bought_together returns the complementary item
        bundles = get_frequently_bought_together(product=self.headphones, limit=2)
        self.assertEqual(len(bundles), 1)
        self.assertEqual(bundles[0].id, self.stand.id)
