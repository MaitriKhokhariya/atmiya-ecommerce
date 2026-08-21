from django.contrib import admin
from apps.catalog.models import Category, Product, ProductImage, ProductVariant

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ("image", "alt_text", "is_primary", "display_order")


class ProductVariantInline(admin.StackedInline):
    model = ProductVariant
    extra = 0
    fields = (
        ("name", "sku", "is_active"),
        ("price", "discount_price", "stock"),
        ("color", "size", "weight_kg"),
        ("image", "display_order"),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "slug", "is_active", "display_order", "created_at")
    list_filter = ("is_active", "parent")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("display_order", "name")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "vendor",
        "category",
        "brand",
        "base_price",
        "discount_price",
        "stock",
        "has_variants",
        "is_active",
        "is_featured",
        "average_rating",
        "created_at",
    )
    list_filter = ("is_active", "is_featured", "has_variants", "category", "brand", "created_at")
    search_fields = ("name", "sku", "brand", "vendor__store_name", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline, ProductVariantInline]
    fieldsets = (
        ("Product Identity", {
            "fields": ("vendor", "category", "name", "slug", "sku", "brand", "description"),
        }),
        ("Pricing & Taxation", {
            "fields": ("base_price", "discount_price", "tax_percentage"),
        }),
        ("Inventory & Configuration", {
            "fields": ("has_variants", "stock", "is_active", "is_featured"),
        }),
        ("Ratings & Reviews Summary", {
            "fields": ("average_rating", "total_reviews"),
            "classes": ("collapse",),
        }),
    )
