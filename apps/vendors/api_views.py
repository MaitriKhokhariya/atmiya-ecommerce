from rest_framework import generics, permissions, status
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from apps.vendors.models import Vendor
from apps.vendors.serializers import (
    VendorPublicSerializer,
    VendorPrivateSerializer,
    VendorApplySerializer,
)
from apps.vendors.selectors import get_approved_vendors, get_vendor_by_user

class APIVendorListView(generics.ListAPIView):
    """
    List all active and approved marketplace vendors.
    """
    serializer_class = VendorPublicSerializer
    permission_classes = [permissions.AllowAny]
    queryset = get_approved_vendors()

    @extend_schema(summary="List all approved marketplace vendors")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APIVendorDetailView(generics.RetrieveAPIView):
    """
    Retrieve public storefront details by store slug.
    """
    serializer_class = VendorPublicSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = "slug"
    queryset = get_approved_vendors()

    @extend_schema(summary="Retrieve public vendor storefront by slug")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APIVendorApplyView(generics.CreateAPIView):
    """
    Submit an application to become a marketplace vendor.
    """
    serializer_class = VendorApplySerializer
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(summary="Apply to become a marketplace vendor")
    def post(self, request, *args, **kwargs):
        if hasattr(request.user, "vendor_profile"):
            return Response(
                {"error": "You already have an existing vendor profile or pending application."},
                status=status.HTTP_400_BAD_REQUEST
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vendor = serializer.save()
        return Response(VendorPrivateSerializer(vendor).data, status=status.HTTP_201_CREATED)


class APIVendorMeView(generics.RetrieveUpdateAPIView):
    """
    Retrieve or update the authenticated vendor's own store settings.
    """
    serializer_class = VendorPrivateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        vendor = get_vendor_by_user(self.request.user)
        if not vendor:
            self.permission_denied(self.request, message="User does not have an associated vendor profile.")
        return vendor

    @extend_schema(summary="Get or update own vendor store settings")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


from rest_framework.views import APIView
from apps.vendors.selectors import (
    get_vendor_dashboard_metrics,
    get_vendor_top_products,
    get_vendor_order_status_distribution,
    get_vendor_recent_sales_trend,
)

class APIVendorAnalyticsView(APIView):
    """
    Returns executive metrics and analytics for the authenticated vendor.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Get executive dashboard analytics for authenticated seller",
        responses={200: {
            "type": "object",
            "properties": {
                "metrics": {"type": "object"},
                "order_status_distribution": {"type": "array", "items": {"type": "object"}},
                "sales_trend_7_days": {"type": "array", "items": {"type": "object"}},
            }
        }},
        tags=["vendors"],
    )
    def get(self, request):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return Response({"error": "No vendor profile found."}, status=status.HTTP_404_NOT_FOUND)

        metrics = get_vendor_dashboard_metrics(vendor)
        status_dist = get_vendor_order_status_distribution(vendor)
        sales_trend = get_vendor_recent_sales_trend(vendor, days=7)

        return Response({
            "metrics": metrics,
            "order_status_distribution": status_dist,
            "sales_trend_7_days": sales_trend,
        })

