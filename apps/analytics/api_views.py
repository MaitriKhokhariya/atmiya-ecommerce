from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.accounts.permissions import IsPlatformAdmin
from apps.analytics.serializers import (
    PlatformKpiSerializer,
    VendorLeaderboardSerializer,
    CategoryRevenueSerializer,
)
from apps.analytics.selectors import (
    get_platform_executive_kpis,
    get_vendor_leaderboard,
    get_category_revenue_distribution,
    get_platform_sales_velocity,
    get_platform_order_status_distribution,
)

class APIPlatformKpiView(APIView):
    """
    Get superadmin platform-wide KPI metrics.
    """
    permission_classes = [permissions.IsAuthenticated, IsPlatformAdmin]

    @extend_schema(responses={200: PlatformKpiSerializer}, summary="Get platform executive KPI metrics (Admin only)")
    def get(self, request):
        kpis = get_platform_executive_kpis()
        return Response(PlatformKpiSerializer(kpis).data)


class APIVendorLeaderboardView(APIView):
    """
    Get vendor performance leaderboard ranked by GMV.
    """
    permission_classes = [permissions.IsAuthenticated, IsPlatformAdmin]

    @extend_schema(responses={200: VendorLeaderboardSerializer(many=True)}, summary="Get vendor revenue leaderboard (Admin only)")
    def get(self, request):
        limit = int(request.query_params.get("limit", 10))
        board = get_vendor_leaderboard(limit=limit)
        return Response(VendorLeaderboardSerializer(board, many=True).data)


class APICategoryRevenueView(APIView):
    """
    Get revenue breakdown by product category.
    """
    permission_classes = [permissions.IsAuthenticated, IsPlatformAdmin]

    @extend_schema(responses={200: CategoryRevenueSerializer(many=True)}, summary="Get category revenue distribution (Admin only)")
    def get(self, request):
        dist = get_category_revenue_distribution()
        return Response(CategoryRevenueSerializer(dist, many=True).data)
