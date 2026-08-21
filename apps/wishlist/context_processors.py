from apps.wishlist.selectors import get_wishlist_count

def wishlist_context(request):
    """
    Exposes global `wishlist_count` to all templates.
    """
    return {
        "wishlist_count": get_wishlist_count(request),
    }
