from typing import Optional, List
from decimal import Decimal
from django.conf import settings
from django.db.models import QuerySet, Q
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product, ProductVariant

from apps.common.caching import (
    get_or_set_cache,
    cache_key_homepage,
    cache_key_categories_tree,
    cache_key_product_detail,
)

def get_active_products() -> QuerySet[Product]:
    """
    Returns all active products from approved & active marketplace vendors.
    Uses select_related and prefetch_related to eliminate N+1 queries.
    """
    return Product.objects.filter(
        is_active=True,
        vendor__approval_status=Vendor.ApprovalStatus.APPROVED,
        vendor__business_status=Vendor.BusinessStatus.ACTIVE,
    ).select_related("category", "vendor").prefetch_related("images", "variants")


def get_featured_products(limit: int = 8) -> List[Product]:
    """
    Returns top featured products for the marketplace homepage showcase with caching.
    """
    def _fetch():
        return list(get_active_products().filter(is_featured=True)[:limit])

    return get_or_set_cache(cache_key_homepage(), _fetch, timeout=getattr(settings, "CACHE_TTL_HOMEPAGE", 300))


def get_product_by_slug(slug: str) -> Optional[Product]:
    """
    Retrieves full details for a product by slug with caching.
    """
    def _fetch():
        return Product.objects.filter(
            slug=slug.strip(),
            is_active=True,
            vendor__approval_status=Vendor.ApprovalStatus.APPROVED,
            vendor__business_status=Vendor.BusinessStatus.ACTIVE,
        ).select_related("category", "vendor").prefetch_related("images", "variants").first()

    return get_or_set_cache(cache_key_product_detail(slug), _fetch, timeout=getattr(settings, "CACHE_TTL_PRODUCT_DETAIL", 900))


def get_root_categories() -> List[Category]:
    """
    Returns root categories with nested subcategories prefetched and cached.
    """
    def _fetch():
        return list(Category.objects.filter(parent__isnull=True, is_active=True).prefetch_related("subcategories"))

    return get_or_set_cache(cache_key_categories_tree(), _fetch, timeout=getattr(settings, "CACHE_TTL_CATEGORIES", 3600))


def get_all_categories() -> QuerySet[Category]:
    """
    Returns all active categories.
    """
    return Category.objects.filter(is_active=True).order_by("display_order", "name")


def get_category_by_slug(slug: str) -> Optional[Category]:
    """
    Finds category by slug.
    """
    return Category.objects.filter(slug=slug.strip(), is_active=True).first()


def get_products_by_category(category: Category) -> QuerySet[Product]:
    """
    Returns all products belonging to a category or its subcategories.
    """
    subcategory_ids = category.subcategories.values_list("id", flat=True)
    category_ids = [category.id] + list(subcategory_ids)
    return get_active_products().filter(category_id__in=category_ids)


def get_vendor_products(vendor: Vendor) -> QuerySet[Product]:
    """
    Returns all products belonging to a specific vendor.
    """
    return Product.objects.filter(vendor=vendor).select_related("category").prefetch_related("images", "variants").order_by("-created_at")


def filter_products(
    *,
    category_slug: Optional[str] = None,
    brand: Optional[str] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    sort_by: str = "newest",
    query: Optional[str] = None,
) -> QuerySet[Product]:
    """
    Applies multi-faceted filters and sorting to the active products catalog.
    """
    products = get_active_products()

    if category_slug:
        cat = get_category_by_slug(category_slug)
        if cat:
            subcategory_ids = cat.subcategories.values_list("id", flat=True)
            category_ids = [cat.id] + list(subcategory_ids)
            products = products.filter(category_id__in=category_ids)

    if brand:
        products = products.filter(brand__iexact=brand.strip())

    if min_price is not None:
        products = products.filter(
            Q(discount_price__gte=min_price) | Q(discount_price__isnull=True, base_price__gte=min_price)
        )

    if max_price is not None:
        products = products.filter(
            Q(discount_price__lte=max_price) | Q(discount_price__isnull=True, base_price__lte=max_price)
        )

    if query:
        q = query.strip()
        products = products.filter(
            Q(name__icontains=q) |
            Q(brand__icontains=q) |
            Q(description__icontains=q) |
            Q(sku__icontains=q) |
            Q(category__name__icontains=q)
        )

    # Sorting options
    if sort_by == "price_asc":
        products = products.order_by("discount_price", "base_price")
    elif sort_by == "price_desc":
        products = products.order_by("-discount_price", "-base_price")
    elif sort_by == "rating":
        products = products.order_by("-average_rating", "-total_reviews")
    elif sort_by == "popular":
        products = products.order_by("-total_reviews", "-created_at")
    else:  # newest default
        products = products.order_by("-created_at")

    return products
