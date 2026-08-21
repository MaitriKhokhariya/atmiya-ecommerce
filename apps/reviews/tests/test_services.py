from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.accounts.models import Address
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.cart.models import Cart
from apps.cart.services import add_item_to_cart
from apps.orders.models import Order
from apps.orders.services import create_order_from_cart, confirm_order_payment
from apps.reviews.models import Review
from apps.reviews.services import (
    create_or_update_review,
    vote_review_helpful,
    add_vendor_reply,
    check_verified_purchase,
)

User = get_user_model()

class ReviewServicesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="rev_svc_user@example.com",
            password="Password123!",
            first_name="Buyer",
            last_name="Reviewer",
        )
        self.other_user = User.objects.create_user(
            email="rev_other_user@example.com",
            password="Password123!",
            first_name="Other",
            last_name="Shopper",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="Buyer Reviewer",
            phone_number="9876543210",
            address_line_1="707 Brigade Road",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560025",
            is_default=True,
        )
        self.vendor_user = User.objects.create_user(
            email="rev_svc_vendor@example.com",
            password="Password123!",
            first_name="Seller",
            last_name="Official",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Official Cookware Store",
            support_email="vendor@cookware.in",
            business_address="Bengaluru",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Kitchen")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Chef Stainless Knife 8 Inch",
            sku="KNF-SS-08",
            brand="Atmiya Cutlery",
            description="Ultra sharp Japanese steel knife",
            base_price=Decimal("1999.00"),
            stock=40,
        )

    def test_verified_purchase_review_and_rating_recalculation(self):
        # 1. Purchase product
        cart = Cart.objects.create(user=self.user)
        add_item_to_cart(cart=cart, product=self.product, quantity=1)
        order = create_order_from_cart(
            user=self.user,
            cart=cart,
            shipping_address=self.address,
            payment_method=Order.PaymentMethod.COD,
        )
        confirm_order_payment(order=order)

        # 2. Check verified status
        self.assertTrue(check_verified_purchase(user=self.user, product=self.product))
        self.assertFalse(check_verified_purchase(user=self.other_user, product=self.product))

        # 3. Create review 1 (5 stars)
        review1 = create_or_update_review(
            user=self.user,
            product=self.product,
            rating=5,
            title="Razor sharp edge",
            comment="Best chef knife in this price range.",
        )
        self.assertTrue(review1.is_verified_purchase)
        self.product.refresh_from_db()
        self.assertEqual(self.product.average_rating, Decimal("5.00"))
        self.assertEqual(self.product.total_reviews, 1)

        # 4. Create review 2 (3 stars)
        review2 = create_or_update_review(
            user=self.other_user,
            product=self.product,
            rating=3,
            title="Decent handle",
            comment="Good weight but needs honing.",
        )
        self.assertFalse(review2.is_verified_purchase)
        self.product.refresh_from_db()
        self.assertEqual(self.product.average_rating, Decimal("4.00"))
        self.assertEqual(self.product.total_reviews, 2)

    def test_helpful_voting_and_vendor_reply(self):
        review = create_or_update_review(
            user=self.user,
            product=self.product,
            rating=5,
            title="Great knife",
            comment="Very sharp and comfortable.",
        )

        # Helpful vote by other user
        voted = vote_review_helpful(user=self.other_user, review_id=review.id)
        self.assertTrue(voted)
        review.refresh_from_db()
        self.assertEqual(review.helpful_count, 1)

        # Duplicate vote by same user
        voted_again = vote_review_helpful(user=self.other_user, review_id=review.id)
        self.assertFalse(voted_again)
        review.refresh_from_db()
        self.assertEqual(review.helpful_count, 1)

        # Official Vendor Reply
        add_vendor_reply(
            vendor_user=self.vendor_user,
            review_id=review.id,
            reply_text="Thank you for choosing Atmiya Cutlery! Happy cooking.",
        )
        review.refresh_from_db()
        self.assertEqual(review.vendor_reply, "Thank you for choosing Atmiya Cutlery! Happy cooking.")
        self.assertIsNotNone(review.vendor_replied_at)
