from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

class ProductViewLog(models.Model):
    """
    Logs customer and guest browsing behavior for personalized real-time recommendations.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="product_views"
    )
    session_key = models.CharField(
        max_length=60,
        blank=True,
        db_index=True
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="view_logs"
    )
    viewed_at = models.DateTimeField(
        auto_now=True,
        db_index=True
    )

    class Meta:
        verbose_name = _("Product View Log")
        verbose_name_plural = _("Product View Logs")
        ordering = ["-viewed_at"]
        indexes = [
            models.Index(fields=["user", "-viewed_at"]),
            models.Index(fields=["session_key", "-viewed_at"]),
        ]

    def __str__(self):
        actor = self.user.email if self.user else f"Session {self.session_key}"
        return f"{actor} viewed '{self.product.name}' at {self.viewed_at:%Y-%m-%d %H:%M}"


class ProductCoOccurrence(models.Model):
    """
    Co-occurrence matrix tracking item pairs frequently purchased together.
    Powering Amazon's 'Frequently Bought Together' bundles.
    """
    product_a = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="co_occurrences_primary"
    )
    product_b = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="co_occurrences_secondary"
    )
    score = models.PositiveIntegerField(
        default=1,
        help_text=_("Number of orders containing both items.")
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Product Co-Occurrence Pair")
        verbose_name_plural = _("Product Co-Occurrence Pairs")
        ordering = ["-score"]
        constraints = [
            models.UniqueConstraint(
                fields=["product_a", "product_b"],
                name="unique_product_pair_cooccurrence"
            )
        ]
        indexes = [
            models.Index(fields=["product_a", "-score"]),
        ]

    def __str__(self):
        return f"({self.product_a.name} + {self.product_b.name}) -> Score: {self.score}"
