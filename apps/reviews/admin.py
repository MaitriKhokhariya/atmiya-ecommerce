from django.contrib import admin
from apps.reviews.models import Review, ReviewImage, ReviewVote

class ReviewImageInline(admin.TabularInline):
    model = ReviewImage
    extra = 0
    readonly_fields = ("image", "created_at")


class ReviewVoteInline(admin.TabularInline):
    model = ReviewVote
    extra = 0
    readonly_fields = ("user", "is_helpful", "created_at")
    can_delete = False


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product",
        "user",
        "rating",
        "title",
        "is_verified_purchase",
        "helpful_count",
        "status",
        "created_at",
    )
    list_filter = ("rating", "status", "is_verified_purchase", "created_at")
    search_fields = ("product__name", "user__email", "title", "comment")
    readonly_fields = ("created_at", "updated_at")
    inlines = [ReviewImageInline, ReviewVoteInline]
