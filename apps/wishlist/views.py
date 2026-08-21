from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import JsonResponse

from apps.catalog.models import Product
from apps.wishlist.models import Wishlist, WishlistItem
from apps.wishlist.services import (
    get_or_create_wishlist,
    add_to_wishlist,
    remove_from_wishlist,
    move_wishlist_item_to_cart,
    clear_wishlist,
)
from apps.wishlist.selectors import get_wishlist_items

class WishlistDetailView(LoginRequiredMixin, View):
    """
    Displays the user's saved wishlist products.
    """
    template_name = "wishlist/wishlist_detail.html"

    def get(self, request, *args, **kwargs):
        wishlist = get_or_create_wishlist(user=request.user)
        items = get_wishlist_items(request.user)

        return render(request, self.template_name, {
            "wishlist": wishlist,
            "items": items,
        })


class AddToWishlistView(LoginRequiredMixin, View):
    """
    Add a product to wishlist.
    """
    def post(self, request, product_id, *args, **kwargs):
        product = get_object_or_404(Product, id=product_id)
        add_to_wishlist(user=request.user, product=product)
        messages.success(request, _("Saved '{}' to your wishlist.").format(product.name))

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            wishlist = get_or_create_wishlist(user=request.user)
            return JsonResponse({
                "status": "success",
                "wishlist_count": wishlist.total_items,
            })

        next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
        if next_url:
            return redirect(next_url)
        return redirect("wishlist:wishlist_detail")


class RemoveFromWishlistView(LoginRequiredMixin, View):
    """
    Remove product from wishlist.
    """
    def post(self, request, product_id, *args, **kwargs):
        remove_from_wishlist(user=request.user, product_id=product_id)
        messages.info(request, _("Item removed from your wishlist."))
        return redirect("wishlist:wishlist_detail")


class MoveToCartView(LoginRequiredMixin, View):
    """
    Move item from wishlist into the shopping cart.
    """
    def post(self, request, product_id, *args, **kwargs):
        try:
            move_wishlist_item_to_cart(user=request.user, product_id=product_id)
            messages.success(request, _("Moved item to your shopping cart!"))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("wishlist:wishlist_detail")
