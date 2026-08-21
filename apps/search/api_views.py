from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter

from apps.search.selectors import (
    get_search_autocomplete,
    get_trending_search_queries,
)

_AUTOCOMPLETE_RESPONSE = {
    "type": "object",
    "properties": {
        "products": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "name": {"type": "string"},
                    "slug": {"type": "string"},
                    "brand": {"type": "string"},
                    "category_name": {"type": "string"},
                    "price": {"type": "number"},
                    "image": {"type": "string", "nullable": True},
                }
            }
        },
        "categories": {
            "type": "array",
            "items": {"type": "object", "properties": {"name": {"type": "string"}, "slug": {"type": "string"}}}
        },
        "brands": {"type": "array", "items": {"type": "string"}},
    }
}

_TRENDING_RESPONSE = {
    "type": "object",
    "properties": {
        "trending": {"type": "array", "items": {"type": "string"}}
    }
}


class APIAutocompleteView(APIView):
    """
    Live autocomplete search suggestion endpoint.
    """
    permission_classes = [permissions.AllowAny]
    throttle_scope = "search"

    @extend_schema(
        parameters=[
            OpenApiParameter(name="q", type=str, required=True, description="Search term prefix (min 2 chars)"),
            OpenApiParameter(name="limit", type=int, required=False, description="Max results per category (default 5)"),
        ],
        responses={200: _AUTOCOMPLETE_RESPONSE},
        summary="Instant search autocomplete suggestions",
        description="Returns matching products, categories, and brands for a given prefix query. Optimized for sub-50ms response.",
        tags=["search"],
    )
    def get(self, request):
        query = request.query_params.get("q", "").strip()
        limit = int(request.query_params.get("limit", 5))
        data = get_search_autocomplete(query=query, limit=limit)
        return Response(data, status=status.HTTP_200_OK)


class APITrendingSearchView(APIView):
    """
    Get top trending marketplace search keywords from the past 7 days.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        responses={200: _TRENDING_RESPONSE},
        summary="Get trending search keywords",
        description="Returns the top-searched keywords on the platform over the last 7 days.",
        tags=["search"],
    )
    def get(self, request):
        trending = get_trending_search_queries(limit=8)
        return Response({"trending": trending}, status=status.HTTP_200_OK)
