from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.reviews.models import Review, ReviewVote

User = get_user_model()

class ReviewModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="rev_model_user@example.com",
            password="Password123!",
            first_name="Reviewer",
            last_name="One",
        )
        self.vendor_user = User.objects.create_user(
            email="rev_model_vendor@example.com",
            password="Password123!",
            first_name="Seller",
            last_name="Rev",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="Review Model Store",
            support_email="vendor@revstore.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Home & Kitchen")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Cast Iron Skillet Pan",
            sku="PAN-CI-01",
            brand="Atmiya Cook",
            description="Pre-seasoned heavy duty iron pan",
            base_price=Decimal("1499.00"),
            stock=25,
        )

    def test_review_creation_and_uniqueness(self):
        review = Review.objects.create(
            product=self.product,
            user=self.user,
            rating=5,
            title="Exceptional quality pan!",
            comment="Heavy duty and pre-seasoned properly. Loved cooking on it.",
            is_verified_purchase=True,
        )
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.status, Review.ReviewStatus.APPROVED)
        self.assertTrue(review.is_verified_purchase)
