from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimeStampedModel

class Review(TimeStampedModel):
    """
    Customer product review with rating (1-5 stars), verified purchase check,
    vendor replies, and helpful votes.
    """
    class ReviewStatus(models.TextChoices):
        APPROVED = "APPROVED", _("Approved / Visible")
        PENDING = "PENDING", _("Pending Moderation")
        FLAGGED = "FLAGGED", _("Flagged for Review")

    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="reviews"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text=_("Rating score between 1 and 5 stars.")
    )
    title = models.CharField(
        max_length=150,
        help_text=_("Headline summarizing your review.")
    )
    comment = models.TextField(
        help_text=_("Detailed feedback about the product.")
    )
    is_verified_purchase = models.BooleanField(
        default=False,
        db_index=True,
        help_text=_("True if customer purchased and received this product on Atmiya.")
    )
    helpful_count = models.PositiveIntegerField(
        default=0,
        help_text=_("Number of customers who found this review helpful.")
    )
    status = models.CharField(
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.APPROVED,
        db_index=True
    )
    
    # Vendor reply thread
    vendor_reply = models.TextField(
        blank=True,
        help_text=_("Official response from the product's seller storefront.")
    )
    vendor_replied_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        verbose_name = _("Customer Review")
        verbose_name_plural = _("Customer Reviews")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "user"],
                name="unique_review_per_user_product"
            )
        ]
        indexes = [
            models.Index(fields=["product", "status", "-created_at"]),
            models.Index(fields=["rating"]),
        ]

    def __str__(self):
        return f"{self.rating}★ review on '{self.product.name}' by {self.user.email}"


class ReviewImage(models.Model):
    """
    Customer uploaded photos supporting their product review.
    """
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name="images"
    )
    image = models.ImageField(
        upload_to="reviews/%Y/%m/",
        help_text=_("Product picture uploaded with review.")
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Review Image")
        verbose_name_plural = _("Review Images")

    def __str__(self):
        return f"Image for Review #{self.review_id}"


class ReviewVote(models.Model):
    """
    Tracks helpful votes on reviews to ensure 1 vote per customer.
    """
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name="votes"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="review_votes"
    )
    is_helpful = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Review Vote")
        verbose_name_plural = _("Review Votes")
        constraints = [
            models.UniqueConstraint(
                fields=["review", "user"],
                name="unique_review_vote_per_user"
            )
        ]

    def __str__(self):
        return f"{self.user.email} voted on Review #{self.review_id}"
