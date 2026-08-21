from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema

from apps.catalog.models import Product
from apps.wishlist.models import Wishlist
from apps.wishlist.serializers import WishlistSerializer, AddToWishlistSerializer
from apps.wishlist.services import (
    get_or_create_wishlist,
    add_to_wishlist,
    remove_from_wishlist,
    move_wishlist_item_to_cart,
    clear_wishlist,
)

_MSG_RESPONSE = {"type": "object", "properties": {"message": {"type": "string"}}}


class APIWishlistView(APIView):
    """
    Retrieve or clear the authenticated user's wishlist.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={200: WishlistSerializer}, summary="Get user's saved wishlist items", tags=["wishlist"])
    def get(self, request):
        wishlist = get_or_create_wishlist(user=request.user)
        return Response(WishlistSerializer(wishlist).data)

    @extend_schema(
        request=None,
        responses={200: _MSG_RESPONSE},
        summary="Clear all items from wishlist",
        tags=["wishlist"],
    )
    def delete(self, request):
        clear_wishlist(user=request.user)
        return Response({"message": "Wishlist cleared successfully."})


class APIWishlistAddView(APIView):
    """
    Add a product to user's wishlist.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=AddToWishlistSerializer,
        responses={200: WishlistSerializer},
        summary="Add item to wishlist",
        tags=["wishlist"],
    )
    def post(self, request):
        serializer = AddToWishlistSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = get_object_or_404(Product, id=serializer.validated_data["product_id"])
        add_to_wishlist(user=request.user, product=product)

        wishlist = get_or_create_wishlist(user=request.user)
        return Response(WishlistSerializer(wishlist).data, status=status.HTTP_200_OK)


class APIWishlistRemoveView(APIView):
    """
    Remove a product from wishlist.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: WishlistSerializer},
        summary="Remove product from wishlist",
        tags=["wishlist"],
    )
    def delete(self, request, product_id):
        remove_from_wishlist(user=request.user, product_id=product_id)
        wishlist = get_or_create_wishlist(user=request.user)
        return Response(WishlistSerializer(wishlist).data)


class APIWishlistMoveToCartView(APIView):
    """
    Move a product from wishlist to active shopping cart.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: WishlistSerializer},
        summary="Move item from wishlist to active cart",
        tags=["wishlist"],
    )
    def post(self, request, product_id):
        move_wishlist_item_to_cart(user=request.user, product_id=product_id)
        wishlist = get_or_create_wishlist(user=request.user)
        return Response(WishlistSerializer(wishlist).data)
