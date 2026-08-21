from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter

from apps.catalog.models import Product
from apps.catalog.serializers import ProductListSerializer
from apps.recommendations.selectors import (
    get_frequently_bought_together,
    get_recommended_for_user,
    get_similar_products,
)

class APIFrequentlyBoughtTogetherView(APIView):
    """
    Get products frequently bought together with a specified product.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        parameters=[
            OpenApiParameter(name="product_id", type=int, required=True, description="Product ID")
        ],
        responses={200: ProductListSerializer(many=True)},
        summary="Get 'Frequently Bought Together' bundle recommendations"
    )
    def get(self, request):
        product_id = request.query_params.get("product_id")
        if not product_id:
            return Response({"error": "product_id parameter is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return Response({"error": "Product not found."}, status=status.HTTP_404_NOT_FOUND)

        bundles = get_frequently_bought_together(product=product, limit=2)
        return Response(ProductListSerializer(bundles, many=True).data)


class APIRelatedProductsView(APIView):
    """
    Get similar/related products.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        parameters=[
            OpenApiParameter(name="product_id", type=int, required=True, description="Product ID")
        ],
        responses={200: ProductListSerializer(many=True)},
        summary="Get similar products in same category"
    )
    def get(self, request):
        product_id = request.query_params.get("product_id")
        if not product_id:
            return Response({"error": "product_id parameter is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return Response({"error": "Product not found."}, status=status.HTTP_404_NOT_FOUND)

        similar = get_similar_products(product=product, limit=4)
        return Response(ProductListSerializer(similar, many=True).data)


class APIRecommendedForYouView(APIView):
    """
    Get personalized recommendations for the current authenticated user or guest session.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        responses={200: ProductListSerializer(many=True)},
        summary="Get personalized 'Recommended for You' product feed"
    )
    def get(self, request):
        session_key = request.session.session_key
        recs = get_recommended_for_user(
            user=request.user if request.user.is_authenticated else None,
            session_key=session_key,
            limit=6
        )
        return Response(ProductListSerializer(recs, many=True).data)
