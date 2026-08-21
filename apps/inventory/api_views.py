from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.vendors.selectors import get_vendor_by_user
from apps.inventory.models import Inventory
from apps.inventory.serializers import InventorySerializer, RestockSerializer
from apps.inventory.selectors import get_vendor_inventories, get_low_stock_inventories
from apps.inventory.services import restock_inventory, adjust_stock

class APIVendorInventoryListView(generics.ListAPIView):
    """
    List all inventory records for the authenticated vendor's storefront.
    """
    serializer_class = InventorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        vendor = get_vendor_by_user(self.request.user)
        if not vendor:
            return Inventory.objects.none()
        status_filter = self.request.query_params.get("status")
        if status_filter == "low":
            return get_low_stock_inventories(vendor=vendor)
        return get_vendor_inventories(vendor=vendor)

    @extend_schema(summary="List inventory items for authenticated vendor")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APIRestockInventoryView(APIView):
    """
    Restock incoming supply units for a specific SKU.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=RestockSerializer, responses={200: InventorySerializer}, summary="Restock units for an inventory SKU")
    def post(self, request, pk):
        vendor = get_vendor_by_user(request.user)
        try:
            inventory = Inventory.objects.get(pk=pk, vendor=vendor)
        except Inventory.DoesNotExist:
            return Response({"error": "Inventory record not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = RestockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        updated_inventory = restock_inventory(
            inventory_id=inventory.id,
            quantity=serializer.validated_data["quantity"],
            reference_id=serializer.validated_data.get("reference_id", ""),
            notes=serializer.validated_data.get("notes", "API restock request"),
        )
        return Response(InventorySerializer(updated_inventory).data)
