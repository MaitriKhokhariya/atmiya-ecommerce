from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart

User = get_user_model()

class OrderViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="order_view_user@example.com",
            password="Password123!",
            first_name="View",
            last_name="Buyer",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="View Buyer",
            phone_number="9876543210",
            address_line_1="101 Grand Tower",
            city="Mumbai",
            state="Maharashtra",
            postal_code="400001",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="order_view_vendor@example.com",
            password="Password123!",
            first_name="Store",
            last_name="Owner",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Order View Store",
            support_email="view@orderstore.in",
            business_address="Mumbai",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Electronics")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Wireless Earphones Pro",
            sku="TWS-PRO-01",
            brand="Atmiya Audio",
            description="Ultra clear noise isolation",
            base_price=Decimal("1999.00"),
            stock=20,
        )
        self.cart = Cart.objects.create(user=self.user)
        add_item_to_cart(cart=self.cart, product=self.product, quantity=1)

    def test_checkout_get_and_post_flow(self):
        self.client.login(email="order_view_user@example.com", password="Password123!")

        # 1. GET checkout page
        response = self.client.get(reverse("orders:checkout"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "orders/checkout.html")
        self.assertContains(response, "Wireless Earphones Pro")

        # 2. POST place order
        response = self.client.post(reverse("orders:checkout"), {
            "shipping_address_id": self.address.id,
            "payment_method": "COD",
            "customer_notes": "Call on delivery",
        })
        self.assertEqual(response.status_code, 302)
        self.assertIn("confirmation", response.url)

    def test_order_history_page(self):
        self.client.login(email="order_view_user@example.com", password="Password123!")
        # Place order
        self.client.post(reverse("orders:checkout"), {
            "shipping_address_id": self.address.id,
            "payment_method": "COD",
        })

        # View History
        response = self.client.get(reverse("orders:order_history"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "orders/order_history.html")
        self.assertContains(response, "Wireless Earphones Pro")

    def test_order_detail_and_confirmation_views(self):
        self.client.login(email="order_view_user@example.com", password="Password123!")
        resp = self.client.post(reverse("orders:checkout"), {
            "shipping_address_id": self.address.id,
            "payment_method": "COD",
        })
        from apps.orders.models import Order
        order = Order.objects.filter(user=self.user).first()
        self.assertIsNotNone(order)

        # Order Confirmation View
        conf_resp = self.client.get(reverse("orders:order_confirmation", kwargs={"order_number": order.order_number}))
        self.assertEqual(conf_resp.status_code, 200)
        self.assertContains(conf_resp, order.order_number)

        # Order Detail View
        det_resp = self.client.get(reverse("orders:order_detail", kwargs={"order_number": order.order_number}))
        self.assertEqual(det_resp.status_code, 200)
        self.assertContains(det_resp, order.order_number)

    def test_cancel_order_view(self):
        self.client.login(email="order_view_user@example.com", password="Password123!")
        self.client.post(reverse("orders:checkout"), {
            "shipping_address_id": self.address.id,
            "payment_method": "COD",
        })
        from apps.orders.models import Order
        order = Order.objects.filter(user=self.user).first()

        cancel_resp = self.client.post(reverse("orders:order_cancel", kwargs={"order_number": order.order_number}), {
            "reason": "Changed my mind",
        })
        self.assertEqual(cancel_resp.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.OrderStatus.CANCELLED)

    def test_vendor_suborders_list_view_and_fulfillment(self):
        self.client.login(email="order_view_user@example.com", password="Password123!")
        self.client.post(reverse("orders:checkout"), {
            "shipping_address_id": self.address.id,
            "payment_method": "COD",
        })
        from apps.orders.models import SubOrder
        sub_order = SubOrder.objects.filter(vendor=self.vendor).first()
        self.assertIsNotNone(sub_order)

        # Login as vendor
        self.client.login(email="order_view_vendor@example.com", password="Password123!")
        list_resp = self.client.get(reverse("orders:vendor_suborders_list"))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, sub_order.sub_order_number)

        # Update status to SHIPPED
        post_resp = self.client.post(reverse("orders:vendor_suborders_list"), {
            "sub_order_id": sub_order.id,
            "new_status": "SHIPPED",
            "courier_partner": "Bluedart",
            "tracking_number": "BD998877",
            "notes": "Package dispatched",
        })
        self.assertEqual(post_resp.status_code, 302)
        sub_order.refresh_from_db()
        self.assertEqual(sub_order.status, SubOrder.SubOrderStatus.SHIPPED)
        self.assertEqual(sub_order.tracking_number, "BD998877")
