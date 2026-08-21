from typing import List, Optional
from django.db.models import QuerySet, Count, Avg, Q

from apps.accounts.models import User
from apps.catalog.models import Product, Category
from apps.cart.models import Cart
from apps.wishlist.models import WishlistItem
from apps.orders.models import OrderItem
from apps.recommendations.models import ProductViewLog, ProductCoOccurrence

def get_frequently_bought_together(product: Product, limit: int = 2) -> List[Product]:
    """
    Returns products that are frequently bought together with the given product.
    Falls back to popular items in the same category if no co-occurrence exists.
    """
    # 1. Check direct co-occurrences
    pair_product_ids = list(
        ProductCoOccurrence.objects.filter(
            product_a=product,
            product_b__is_active=True,
            product_b__stock__gt=0,
        ).order_by("-score").values_list("product_b_id", flat=True)[:limit]
    )

    if pair_product_ids:
        products = list(
            Product.objects.filter(id__in=pair_product_ids)
            .select_related("category", "vendor")
            .prefetch_related("images")
        )
        if len(products) >= limit:
            return products

    # 2. Fallback: Top rated complementary items in same category
    exclude_ids = [product.id] + pair_product_ids
    fallback_items = list(
        Product.objects.filter(
            category=product.category,
            is_active=True,
            stock__gt=0,
        ).exclude(id__in=exclude_ids).order_by("-average_rating", "-total_reviews")[:(limit - len(pair_product_ids))]
    )

    return (pair_product_ids and products or []) + fallback_items


def get_recommended_for_user(
    *,
    user: Optional[User] = None,
    session_key: Optional[str] = None,
    limit: int = 6,
) -> List[Product]:
    """
    Hybrid personalized recommendation engine:
    1. Extracts interest signals from recent views, wishlist items, and past order history.
    2. Suggests top products matching those categories and brands.
    3. Cold start fallback to highest rated best-sellers.
    """
    interested_category_ids = set()
    interested_brand_names = set()
    viewed_product_ids = set()

    # A. Logged-in user history
    if user and user.is_authenticated:
        # From browsing history
        recent_views = ProductViewLog.objects.filter(user=user).select_related("product")[:10]
        for v in recent_views:
            interested_category_ids.add(v.product.category_id)
            if v.product.brand:
                interested_brand_names.add(v.product.brand)
            viewed_product_ids.add(v.product_id)

        # From wishlist
        wishlist_items = WishlistItem.objects.filter(wishlist__user=user).select_related("product")[:5]
        for w in wishlist_items:
            interested_category_ids.add(w.product.category_id)
            viewed_product_ids.add(w.product_id)

        # From order history
        ordered_items = OrderItem.objects.filter(sub_order__order__user=user).select_related("product")[:10]
        for o in ordered_items:
            interested_category_ids.add(o.product.category_id)
            viewed_product_ids.add(o.product_id)

    # B. Anonymous guest session browsing history
    elif session_key:
        recent_views = ProductViewLog.objects.filter(session_key=session_key).select_related("product")[:10]
        for v in recent_views:
            interested_category_ids.add(v.product.category_id)
            if v.product.brand:
                interested_brand_names.add(v.product.brand)
            viewed_product_ids.add(v.product_id)

    # Personalized matching query
    if interested_category_ids or interested_brand_names:
        recs = Product.objects.filter(
            is_active=True,
            stock__gt=0,
        ).filter(
            Q(category_id__in=interested_category_ids) | Q(brand__in=interested_brand_names)
        ).exclude(id__in=viewed_product_ids).select_related("category", "vendor").prefetch_related("images").order_by("-average_rating", "-created_at")[:limit]
        
        result_list = list(recs)
        if len(result_list) >= 4:
            return result_list

    # Cold start fallback: Marketplace Best Sellers
    return list(
        Product.objects.filter(
            is_active=True,
            stock__gt=0,
        ).select_related("category", "vendor").prefetch_related("images").order_by("-average_rating", "-total_reviews")[:limit]
    )


def get_similar_products(product: Product, limit: int = 4) -> List[Product]:
    """
    Returns products that are similar in category, subcategory, or brand.
    """
    return list(
        Product.objects.filter(
            category=product.category,
            is_active=True,
            stock__gt=0,
        ).exclude(id=product.id).select_related("category", "vendor").prefetch_related("images").order_by("-average_rating")[:limit]
    )


def get_cart_cross_sell_recommendations(cart: Cart, limit: int = 4) -> List[Product]:
    """
    Recommends accessories and cross-sell items based on all items currently in the cart.
    """
    cart_product_ids = list(cart.items.values_list("product_id", flat=True))
    if not cart_product_ids:
        return []

    # Find co-occurrences of items in cart
    co_occurred_ids = list(
        ProductCoOccurrence.objects.filter(
            product_a_id__in=cart_product_ids,
            product_b__is_active=True,
            product_b__stock__gt=0,
        ).exclude(product_b_id__in=cart_product_ids).order_by("-score").values_list("product_b_id", flat=True)[:limit]
    )

    if co_occurred_ids:
        return list(
            Product.objects.filter(id__in=co_occurred_ids)
            .select_related("category", "vendor")
            .prefetch_related("images")
        )

    # Fallback to complementary category products
    cart_category_ids = list(cart.items.values_list("product__category_id", flat=True))
    return list(
        Product.objects.filter(
            category_id__in=cart_category_ids,
            is_active=True,
            stock__gt=0,
        ).exclude(id__in=cart_product_ids).order_by("-average_rating")[:limit]
    )
