from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product
from apps.reviews.models import Review

User = get_user_model()

class ReviewViewsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="rev_view_user@example.com",
            password="Password123!",
            first_name="View",
            last_name="Reviewer",
        )
        self.vendor_user = User.objects.create_user(
            email="rev_view_vendor@example.com",
            password="Password123!",
            first_name="Vendor",
            last_name="Owner",
            role=User.Role.VENDOR,
        )
        self.vendor = Vendor.objects.create(
            user=self.vendor_user,
            store_name="View Reviews Store",
            support_email="view@reviews.in",
            business_address="Delhi",
            approval_status=Vendor.ApprovalStatus.APPROVED,
            business_status=Vendor.BusinessStatus.ACTIVE,
        )
        self.category = Category.objects.create(name="Home")
        self.product = Product.objects.create(
            vendor=self.vendor,
            category=self.category,
            name="Aromatherapy Essential Oil Diffuser",
            sku="DIF-ARM-01",
            brand="Atmiya Home",
            description="Ultrasonic cool mist aroma diffuser",
            base_price=Decimal("1299.00"),
            stock=30,
        )

    def test_submit_review_post_flow(self):
        self.client.login(email="rev_view_user@example.com", password="Password123!")

        url = reverse("reviews:submit_review", kwargs={"slug": self.product.slug})
        data = {
            "rating": 5,
            "title": "Soothing aroma and quiet motor",
            "comment": "Works flawlessly throughout the night. Very quiet.",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)

        self.assertEqual(Review.objects.count(), 1)
        rev = Review.objects.first()
        self.assertEqual(rev.rating, 5)
        self.assertEqual(rev.title, "Soothing aroma and quiet motor")

    def test_vote_helpful_and_vendor_reply_views(self):
        from apps.reviews.services import create_or_update_review
        rev = create_or_update_review(
            user=self.user,
            product=self.product,
            rating=5,
            title="Great product",
            comment="Loved it",
        )

        # Peer user votes helpful
        peer = User.objects.create_user(email="peer_rev@example.com", password="Password123!")
        self.client.login(email="peer_rev@example.com", password="Password123!")
        vote_resp = self.client.post(reverse("reviews:vote_helpful", kwargs={"review_id": rev.id}))
        self.assertEqual(vote_resp.status_code, 302)
        rev.refresh_from_db()
        self.assertEqual(rev.helpful_count, 1)

        # Vendor replies
        self.client.login(email="rev_view_vendor@example.com", password="Password123!")
        reply_resp = self.client.post(reverse("reviews:vendor_reply", kwargs={"review_id": rev.id}), {
            "reply_text": "Thank you for loving our diffuser!",
        })
        self.assertEqual(reply_resp.status_code, 302)
        rev.refresh_from_db()
        self.assertEqual(rev.vendor_reply, "Thank you for loving our diffuser!")
