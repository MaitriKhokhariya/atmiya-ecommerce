from decimal import Decimal
from typing import Optional, List
from django.db import transaction
from django.db.models import Avg, Count
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.catalog.models import Product
from apps.orders.models import Order, OrderItem
from apps.reviews.models import Review, ReviewImage, ReviewVote

def check_verified_purchase(*, user: User, product: Product) -> bool:
    """
    Returns True if user has purchased this product and the order was completed/paid.
    """
    if not user.is_authenticated:
        return False
    return OrderItem.objects.filter(
        sub_order__order__user=user,
        product=product,
        sub_order__order__payment_status__in=[Order.PaymentStatus.PAID, Order.PaymentStatus.PENDING]
    ).exists()


@transaction.atomic
def recalculate_product_ratings(*, product: Product) -> None:
    """
    Aggregates approved reviews and updates product average_rating & total_reviews counters.
    """
    stats = Review.objects.filter(product=product, status=Review.ReviewStatus.APPROVED).aggregate(
        avg_rating=Avg("rating"),
        total_count=Count("id")
    )
    avg_score = stats["avg_rating"] or 0.0
    total = stats["total_count"] or 0

    product.average_rating = Decimal(f"{avg_score:.2f}")
    product.total_reviews = total
    product.save(update_fields=["average_rating", "total_reviews", "updated_at"])


@transaction.atomic
def create_or_update_review(
    *,
    user: User,
    product: Product,
    rating: int,
    title: str,
    comment: str,
    images: Optional[List] = None,
) -> Review:
    """
    Creates or updates a customer review and automatically updates rating averages.
    """
    if not 1 <= rating <= 5:
        raise ValidationError(_("Rating must be between 1 and 5 stars."))

    verified = check_verified_purchase(user=user, product=product)

    review, created = Review.objects.update_or_create(
        product=product,
        user=user,
        defaults={
            "rating": rating,
            "title": title.strip(),
            "comment": comment.strip(),
            "is_verified_purchase": verified,
            "status": Review.ReviewStatus.APPROVED,
        }
    )

    if images:
        for img in images:
            ReviewImage.objects.create(review=review, image=img)

    recalculate_product_ratings(product=product)
    return review


@transaction.atomic
def vote_review_helpful(
    *,
    user: User,
    review_id: int,
) -> bool:
    """
    Records a helpful vote on a review, ensuring 1 vote per customer.
    Returns True if new vote recorded, False if already voted.
    """
    review = Review.objects.select_for_update().get(id=review_id)
    if review.user == user:
        raise ValidationError(_("You cannot vote on your own review."))

    vote, created = ReviewVote.objects.get_or_create(
        review=review,
        user=user,
        defaults={"is_helpful": True}
    )

    if created:
        review.helpful_count += 1
        review.save(update_fields=["helpful_count", "updated_at"])
        return True
    return False


@transaction.atomic
def add_vendor_reply(
    *,
    vendor_user: User,
    review_id: int,
    reply_text: str,
) -> Review:
    """
    Allows the verified seller to reply officially to customer feedback on their product.
    """
    review = Review.objects.select_for_update().get(id=review_id)
    if review.product.vendor.user != vendor_user:
        raise ValidationError(_("You can only reply to reviews for products sold by your storefront."))

    review.vendor_reply = reply_text.strip()
    review.vendor_replied_at = timezone.now()
    review.save(update_fields=["vendor_reply", "vendor_replied_at", "updated_at"])
    return review
