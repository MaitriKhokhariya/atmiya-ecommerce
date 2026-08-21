from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import View
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import JsonResponse

from apps.catalog.models import Product, ProductVariant
from apps.cart.models import Cart, CartItem
from apps.cart.services import (
    get_or_create_cart,
    add_item_to_cart,
    update_cart_item_quantity,
    remove_item_from_cart,
    clear_cart,
)
from apps.cart.selectors import get_user_or_session_cart, get_cart_items

def _get_cart(request) -> Cart:
    if not request.session.session_key:
        request.session.create()
    return get_or_create_cart(
        user=request.user if request.user.is_authenticated else None,
        session_key=request.session.session_key
    )

class CartDetailView(View):
    """
    Displays full shopping cart breakdown with line item prices, savings, and order summary.
    """
    template_name = "cart/cart_detail.html"

    def get(self, request, *args, **kwargs):
        cart = _get_cart(request)
        items = get_cart_items(cart)

        context = {
            "cart": cart,
            "items": items,
        }
        return render(request, self.template_name, context)


class AddToCartView(View):
    """
    POST endpoint to add a product or variant to cart.
    Supports both traditional form POST and AJAX responses.
    """
    def post(self, request, *args, **kwargs):
        product_id = request.POST.get("product_id")
        variant_id = request.POST.get("variant_id")
        quantity = int(request.POST.get("quantity", 1))

        product = get_object_or_404(Product, id=product_id)
        variant = get_object_or_404(ProductVariant, id=variant_id, product=product) if variant_id else None

        cart = _get_cart(request)

        try:
            cart_item = add_item_to_cart(cart=cart, product=product, variant=variant, quantity=quantity)
            item_name = variant.name if variant else product.name
            messages.success(request, _("Added '{}' to your shopping cart.").format(item_name))

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({
                    "status": "success",
                    "cart_count": cart.total_items_count,
                    "item_name": item_name,
                })
        except Exception as e:
            messages.error(request, str(e))
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse({"status": "error", "message": str(e)}, status=400)

        next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
        if next_url:
            return redirect(next_url)
        return redirect("cart:cart_detail")


class UpdateCartItemView(View):
    """
    Update item quantity from cart detail page.
    """
    def post(self, request, item_id, *args, **kwargs):
        quantity = int(request.POST.get("quantity", 1))
        cart = _get_cart(request)

        try:
            update_cart_item_quantity(cart=cart, item_id=item_id, quantity=quantity)
            messages.success(request, _("Cart updated."))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("cart:cart_detail")


class RemoveCartItemView(View):
    """
    Delete an item from cart.
    """
    def post(self, request, item_id, *args, **kwargs):
        cart = _get_cart(request)
        remove_item_from_cart(cart=cart, item_id=item_id)
        messages.info(request, _("Item removed from your cart."))
        return redirect("cart:cart_detail")


class ClearCartView(View):
    """
    Empty the shopping cart.
    """
    def post(self, request, *args, **kwargs):
        cart = _get_cart(request)
        clear_cart(cart=cart)
        messages.info(request, _("Your shopping cart is now empty."))
        return redirect("cart:cart_detail")
