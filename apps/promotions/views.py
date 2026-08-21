from django.shortcuts import render, redirect
from django.views.generic import View, ListView
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import JsonResponse

from apps.cart.services import get_or_create_cart
from apps.promotions.selectors import get_active_coupons
from apps.promotions.services import validate_and_apply_coupon_to_cart, remove_coupon_from_cart

def _get_cart(request):
    if not request.session.session_key:
        request.session.create()
    return get_or_create_cart(
        user=request.user if request.user.is_authenticated else None,
        session_key=request.session.session_key
    )

class CouponDealsView(View):
    """
    Public showcase of available vouchers, discounts, and marketplace promotions.
    """
    template_name = "promotions/coupon_list.html"

    def get(self, request, *args, **kwargs):
        coupons = get_active_coupons()
        return render(request, self.template_name, {"coupons": coupons})


class ApplyCouponView(View):
    """
    Handles coupon code submission from the shopping cart page.
    """
    def post(self, request, *args, **kwargs):
        coupon_code = (request.POST.get("coupon_code") or request.POST.get("code") or "").strip()
        cart = _get_cart(request)

        if not coupon_code:
            messages.warning(request, _("Please enter a valid coupon code."))
            return redirect("cart:cart_detail")

        try:
            coupon = validate_and_apply_coupon_to_cart(
                cart=cart,
                coupon_code=coupon_code,
                user=request.user if request.user.is_authenticated else None,
            )
            messages.success(request, _("Coupon '{}' applied successfully! Savings: ₹{}").format(
                coupon.code, cart.coupon_discount
            ))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("cart:cart_detail")


class RemoveCouponView(View):
    """
    Removes applied coupon from the cart.
    """
    def post(self, request, *args, **kwargs):
        cart = _get_cart(request)
        remove_coupon_from_cart(cart=cart)
        messages.info(request, _("Coupon removed from your cart."))
        return redirect("cart:cart_detail")
