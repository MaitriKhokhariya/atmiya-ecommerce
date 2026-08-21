from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema

from apps.cart.services import get_or_create_cart
from apps.cart.serializers import CartSerializer
from apps.promotions.models import Coupon
from apps.promotions.serializers import CouponSerializer, ApplyCouponSerializer
from apps.promotions.selectors import get_active_coupons
from apps.promotions.services import validate_and_apply_coupon_to_cart, remove_coupon_from_cart

class APICouponListView(generics.ListAPIView):
    """
    List all active promotional coupons available for use.
    """
    queryset = get_active_coupons()
    serializer_class = CouponSerializer
    permission_classes = [permissions.AllowAny]

    @extend_schema(summary="List all active marketplace coupons")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class APIApplyCouponView(APIView):
    """
    Apply a coupon code to the active shopping cart.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=ApplyCouponSerializer, responses={200: CartSerializer}, summary="Apply coupon code to cart")
    def post(self, request):
        serializer = ApplyCouponSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not request.session.session_key:
            request.session.create()

        cart = get_or_create_cart(
            user=request.user if request.user.is_authenticated else None,
            session_key=request.session.session_key
        )

        try:
            coupon = validate_and_apply_coupon_to_cart(
                cart=cart,
                coupon_code=serializer.validated_data["code"],
                user=request.user if request.user.is_authenticated else None,
            )
            return Response({
                "message": f"Coupon '{coupon.code}' applied successfully!",
                "cart": CartSerializer(cart).data,
            })
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class APIRemoveCouponView(APIView):
    """
    Remove the currently applied coupon from the active cart.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses={200: CartSerializer}, summary="Remove coupon code from cart")
    def delete(self, request):
        if not request.session.session_key:
            request.session.create()

        cart = get_or_create_cart(
            user=request.user if request.user.is_authenticated else None,
            session_key=request.session.session_key
        )
        remove_coupon_from_cart(cart=cart)
        return Response({
            "message": "Coupon removed from cart.",
            "cart": CartSerializer(cart).data,
        })
