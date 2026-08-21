from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field
from apps.vendors.serializers import VendorPublicSerializer
from apps.catalog.models import Category, Product, ProductImage, ProductVariant

class CategorySerializer(serializers.ModelSerializer):
    subcategories_count = serializers.IntegerField(source="subcategories.count", read_only=True)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "parent",
            "description",
            "icon",
            "image",
            "subcategories_count",
        ]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "alt_text", "is_primary", "display_order"]


class ProductVariantSerializer(serializers.ModelSerializer):
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)

    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "name",
            "sku",
            "price",
            "discount_price",
            "effective_price",
            "discount_percentage",
            "stock",
            "color",
            "size",
            "weight_kg",
            "image",
            "is_active",
        ]


class ProductListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    vendor_name = serializers.CharField(source="vendor.store_name", read_only=True)
    vendor_slug = serializers.CharField(source="vendor.slug", read_only=True)
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    discount_percentage = serializers.IntegerField(read_only=True)
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "sku",
            "brand",
            "category",
            "category_name",
            "vendor",
            "vendor_name",
            "vendor_slug",
            "base_price",
            "discount_price",
            "effective_price",
            "discount_percentage",
            "has_variants",
            "stock",
            "average_rating",
            "total_reviews",
            "primary_image",
            "created_at",
        ]

    @extend_schema_field(serializers.URLField(allow_null=True))
    def get_primary_image(self, obj) -> str | None:
        image = obj.primary_image
        if image and image.image:
            return image.image.url
        return None


class ProductDetailSerializer(ProductListSerializer):
    vendor = VendorPublicSerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            "description",
            "tax_percentage",
            "images",
            "variants",
        ]
