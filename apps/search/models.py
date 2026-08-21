from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _

class SearchQueryLog(models.Model):
    """
    Logs user search queries for analytics, trending search suggestions, and search relevance tuning.
    """
    query = models.CharField(max_length=255, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="search_logs"
    )
    session_key = models.CharField(max_length=60, blank=True)
    results_count = models.PositiveIntegerField(default=0)
    searched_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("Search Query Log")
        verbose_name_plural = _("Search Query Logs")
        ordering = ["-searched_at"]
        indexes = [
            models.Index(fields=["query", "-searched_at"]),
        ]

    def __str__(self):
        return f"'{self.query}' ({self.results_count} results) at {self.searched_at:%Y-%m-%d %H:%M}"
