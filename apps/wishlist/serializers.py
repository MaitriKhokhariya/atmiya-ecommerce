from rest_framework import serializers
from apps.catalog.serializers import ProductListSerializer
from apps.wishlist.models import Wishlist, WishlistItem

class WishlistItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)

    class Meta:
        model = WishlistItem
        fields = ["id", "product", "created_at"]


class WishlistSerializer(serializers.ModelSerializer):
    items = WishlistItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)

    class Meta:
        model = Wishlist
        fields = ["id", "total_items", "items", "updated_at"]


class AddToWishlistSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
