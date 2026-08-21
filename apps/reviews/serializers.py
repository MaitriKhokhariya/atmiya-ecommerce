from rest_framework import serializers
from apps.reviews.models import Review, ReviewImage

class ReviewImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReviewImage
        fields = ["id", "image", "created_at"]


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.get_full_name", read_only=True)
    images = ReviewImageSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Review
        fields = [
            "id",
            "product",
            "user",
            "user_name",
            "rating",
            "title",
            "comment",
            "is_verified_purchase",
            "helpful_count",
            "status",
            "status_display",
            "vendor_reply",
            "vendor_replied_at",
            "images",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "is_verified_purchase", "helpful_count", "status", "vendor_reply", "vendor_replied_at"]


class CreateReviewSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
    title = serializers.CharField(max_length=150)
    comment = serializers.CharField()


class VendorReplySerializer(serializers.Serializer):
    reply_text = serializers.CharField()
