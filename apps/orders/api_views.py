from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema

from apps.accounts.models import Address
from apps.vendors.selectors import get_vendor_by_user
from apps.cart.services import get_or_create_cart
from apps.orders.models import Order, SubOrder
from apps.orders.serializers import (
    OrderSerializer,
    SubOrderSerializer,
    CheckoutRequestSerializer,
    UpdateSubOrderStatusSerializer,
)
from apps.orders.selectors import (
    get_user_orders,
    get_order_by_number,
    get_vendor_suborders,
    get_suborder_by_number,
)
from apps.orders.services import (
    create_order_from_cart,
    update_suborder_status,
    cancel_order,
)

class APIOrderListView(generics.ListAPIView):
    """
    List all orders placed by the authenticated customer.
    """
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return get_user_orders(self.request.user)

    @extend_schema(summary="List customer order history")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APIOrderDetailView(APIView):
    """
    Retrieve single order by order_number.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={200: OrderSerializer}, summary="Get order details by order_number")
    def get(self, request, order_number):
        order = get_order_by_number(order_number=order_number, user=request.user)
        if not order:
            return Response({"error": "Order not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(OrderSerializer(order).data)


class APICheckoutView(APIView):
    """
    Convert the active shopping cart into a placed multi-vendor order.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=CheckoutRequestSerializer, responses={201: OrderSerializer}, summary="Place order from shopping cart")
    def post(self, request):
        serializer = CheckoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        address = get_object_or_404(Address, id=serializer.validated_data["shipping_address_id"], user=request.user)
        cart = get_or_create_cart(user=request.user)

        try:
            order = create_order_from_cart(
                user=request.user,
                cart=cart,
                shipping_address=address,
                payment_method=serializer.validated_data.get("payment_method", Order.PaymentMethod.COD),
                customer_notes=serializer.validated_data.get("customer_notes", ""),
            )
            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class APIVendorSubOrderListView(generics.ListAPIView):
    """
    List sub-orders routed to the authenticated vendor storefront.
    """
    serializer_class = SubOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        vendor = get_vendor_by_user(self.request.user)
        if not vendor:
            return SubOrder.objects.none()
        status_filter = self.request.query_params.get("status")
        return get_vendor_suborders(vendor=vendor, status=status_filter)

    @extend_schema(summary="List vendor sub-orders for fulfillment")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APIUpdateSubOrderStatusView(APIView):
    """
    Update lifecycle status of a vendor sub-order.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=UpdateSubOrderStatusSerializer, responses={200: SubOrderSerializer}, summary="Update sub-order fulfillment status")
    def post(self, request, sub_order_number):
        vendor = get_vendor_by_user(request.user)
        sub_order = get_suborder_by_number(sub_order_number=sub_order_number, vendor=vendor)
        if not sub_order:
            return Response({"error": "Sub-order not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = UpdateSubOrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated_suborder = update_suborder_status(
            sub_order_id=sub_order.id,
            new_status=serializer.validated_data["status"],
            changed_by=request.user,
            notes=serializer.validated_data.get("notes", ""),
            tracking_number=serializer.validated_data.get("tracking_number", ""),
            courier_partner=serializer.validated_data.get("courier_partner", ""),
        )
        return Response(SubOrderSerializer(updated_suborder).data)
