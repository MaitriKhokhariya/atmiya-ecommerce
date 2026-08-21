from typing import Optional, Dict
from django.db.models import QuerySet, Count
from apps.accounts.models import User
from apps.catalog.models import Product
from apps.reviews.models import Review

def get_approved_reviews_for_product(product: Product) -> QuerySet[Review]:
    """
    Returns approved customer reviews for a product with related user and gallery images.
    """
    return Review.objects.filter(
        product=product,
        status=Review.ReviewStatus.APPROVED
    ).select_related("user").prefetch_related("images").order_by("-is_verified_purchase", "-helpful_count", "-created_at")


def get_user_review_for_product(user: User, product: Product) -> Optional[Review]:
    """
    Returns the user's existing review on this product if present.
    """
    if not user.is_authenticated:
        return None
    return Review.objects.filter(user=user, product=product).first()


def get_rating_breakdown(product: Product) -> Dict[int, Dict[str, int]]:
    """
    Computes percentage breakdown for 5, 4, 3, 2, 1 stars for rating bar display.
    """
    total = product.total_reviews
    counts = Review.objects.filter(
        product=product,
        status=Review.ReviewStatus.APPROVED
    ).values("rating").annotate(count=Count("id"))

    count_map = {item["rating"]: item["count"] for item in counts}
    breakdown = {}

    for star in [5, 4, 3, 2, 1]:
        star_count = count_map.get(star, 0)
        pct = round((star_count / total * 100)) if total > 0 else 0
        breakdown[star] = {
            "count": star_count,
            "percentage": pct,
        }

    return breakdown
