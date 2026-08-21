from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema

from apps.catalog.models import Product, ProductVariant
from apps.cart.models import Cart
from apps.cart.serializers import (
    CartSerializer,
    CartItemSerializer,
    AddToCartSerializer,
    UpdateCartItemSerializer,
)
from apps.cart.services import (
    get_or_create_cart,
    add_item_to_cart,
    update_cart_item_quantity,
    remove_item_from_cart,
    clear_cart,
)

def _get_request_cart(request) -> Cart:
    if not request.session.session_key:
        request.session.create()
    return get_or_create_cart(
        user=request.user if request.user.is_authenticated else None,
        session_key=request.session.session_key
    )

class APICartView(APIView):
    """
    Get the current user's or guest's shopping cart or clear it.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses={200: CartSerializer}, summary="Get active shopping cart with calculated totals")
    def get(self, request):
        cart = _get_request_cart(request)
        return Response(CartSerializer(cart).data)

    @extend_schema(
        summary="Empty all items from the shopping cart",
        request=None,
        responses={200: {"type": "object", "properties": {"message": {"type": "string"}}}},
        tags=["cart"],
    )
    def delete(self, request):
        cart = _get_request_cart(request)
        clear_cart(cart=cart)
        return Response({"message": "Cart cleared successfully."})


class APICartAddView(APIView):
    """
    Add a product or variant to the shopping cart.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=AddToCartSerializer, responses={200: CartSerializer}, summary="Add item to shopping cart")
    def post(self, request):
        serializer = AddToCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = get_object_or_404(Product, id=serializer.validated_data["product_id"])
        variant_id = serializer.validated_data.get("variant_id")
        variant = get_object_or_404(ProductVariant, id=variant_id, product=product) if variant_id else None
        quantity = serializer.validated_data.get("quantity", 1)

        cart = _get_request_cart(request)
        add_item_to_cart(cart=cart, product=product, variant=variant, quantity=quantity)
        return Response(CartSerializer(cart).data, status=status.HTTP_200_OK)


class APICartItemUpdateView(APIView):
    """
    Update the quantity of a specific cart item or remove it.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=UpdateCartItemSerializer,
        responses={200: CartSerializer},
        summary="Update cart item quantity",
        tags=["cart"],
    )
    def post(self, request, item_id):
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cart = _get_request_cart(request)
        update_cart_item_quantity(cart=cart, item_id=item_id, quantity=serializer.validated_data["quantity"])
        return Response(CartSerializer(cart).data)

    @extend_schema(
        summary="Remove item from shopping cart",
        request=None,
        responses={200: CartSerializer},
        tags=["cart"],
    )
    def delete(self, request, item_id):
        cart = _get_request_cart(request)
        remove_item_from_cart(cart=cart, item_id=item_id)
        return Response(CartSerializer(cart).data)
