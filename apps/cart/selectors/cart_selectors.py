from typing import Optional
from django.db.models import QuerySet
from apps.accounts.models import User
from apps.cart.models import Cart, CartItem

def get_user_or_session_cart(request) -> Optional[Cart]:
    """
    Retrieves the shopping cart associated with the current HTTP request.
    """
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        return Cart.objects.filter(user=user).prefetch_related(
            "items__product__vendor",
            "items__product__images",
            "items__variant"
        ).first()

    session = getattr(request, "session", None)
    session_key = session.session_key if session else None
    if not session_key:
        return None

    return Cart.objects.filter(user=None, session_key=session_key).prefetch_related(
        "items__product__vendor",
        "items__product__images",
        "items__variant"
    ).first()


def get_cart_items(cart: Cart) -> QuerySet[CartItem]:
    """
    Returns items for a cart with related product, variant, images and vendor prefetched.
    """
    return cart.items.select_related("product__vendor", "variant").prefetch_related("product__images").all()


def get_cart_count(request) -> int:
    """
    Returns total units in cart for navbar badge display.
    """
    cart = get_user_or_session_cart(request)
    if cart:
        return cart.total_items_count
    return 0
