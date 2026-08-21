from rest_framework import generics, permissions, filters
from drf_spectacular.utils import extend_schema

from apps.catalog.models import Category, Product
from apps.catalog.serializers import (
    CategorySerializer,
    ProductListSerializer,
    ProductDetailSerializer,
)
from apps.catalog.selectors import (
    get_all_categories,
    get_active_products,
)

class APICategoryListView(generics.ListAPIView):
    """
    List all active hierarchical categories.
    """
    serializer_class = CategorySerializer
    permission_classes = [permissions.AllowAny]
    queryset = get_all_categories()

    @extend_schema(summary="List all product categories")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APIProductListView(generics.ListAPIView):
    """
    List and filter active catalog products with pagination.
    """
    serializer_class = ProductListSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "brand", "description", "category__name", "sku"]
    ordering_fields = ["base_price", "discount_price", "created_at", "average_rating"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = get_active_products()
        category_slug = self.request.query_params.get("category")
        if category_slug:
            qs = qs.filter(category__slug=category_slug)
        brand = self.request.query_params.get("brand")
        if brand:
            qs = qs.filter(brand__iexact=brand)
        return qs

    @extend_schema(summary="List active products with search and filtering")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APIProductDetailView(generics.RetrieveAPIView):
    """
    Retrieve comprehensive product details, gallery images, and variants.
    """
    serializer_class = ProductDetailSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"
    queryset = get_active_products()

    @extend_schema(summary="Retrieve product detail by slug")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
