from typing import Optional
from django.db.models import QuerySet
from apps.accounts.models import User
from apps.catalog.models import Product
from apps.wishlist.models import Wishlist, WishlistItem

def get_user_wishlist(user: User) -> Optional[Wishlist]:
    """
    Returns the wishlist for an authenticated user.
    """
    if not user.is_authenticated:
        return None
    return Wishlist.objects.filter(user=user).prefetch_related("items__product__images", "items__product__vendor").first()


def get_wishlist_items(user: User) -> QuerySet[WishlistItem]:
    """
    Returns all items in user's wishlist with optimized relations.
    """
    if not user.is_authenticated:
        return WishlistItem.objects.none()
    return WishlistItem.objects.filter(wishlist__user=user).select_related("product__vendor").prefetch_related("product__images")


def get_wishlist_count(request) -> int:
    """
    Returns count of saved items in wishlist for badge display.
    """
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        wishlist = get_user_wishlist(user)
        return wishlist.total_items if wishlist else 0
    return 0


def is_product_in_wishlist(user: User, product: Product) -> bool:
    """
    Checks if a product is already saved in the user's wishlist.
    """
    if not user.is_authenticated:
        return False
    return WishlistItem.objects.filter(wishlist__user=user, product=product).exists()
