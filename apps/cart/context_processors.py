from apps.cart.selectors import get_cart_count, get_user_or_session_cart

def cart_context(request):
    """
    Exposes global `cart_count` and `user_cart` to all Django templates.
    """
    return {
        "cart_count": get_cart_count(request),
        "user_cart": get_user_or_session_cart(request),
    }
