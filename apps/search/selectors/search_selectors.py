from decimal import Decimal
from typing import Dict, Any, List, Optional
from django.db.models import QuerySet, Q, Count, Max, Min, Case, When, Value, IntegerField
from django.utils import timezone
from datetime import timedelta

from apps.catalog.models import Product, Category
from apps.search.models import SearchQueryLog

def search_products(
    *,
    query: str,
    category_slug: Optional[str] = None,
    brand: Optional[str] = None,
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    sort_by: str = "relevance",
) -> QuerySet[Product]:
    """
    Executes a relevance-ranked, multi-attribute full-text search across active marketplace catalog products.
    """
    clean_query = query.strip() if query else ""
    products = Product.objects.filter(is_active=True).select_related("category", "vendor").prefetch_related("images")

    if clean_query:
        # Multi-term token matching
        tokens = clean_query.split()
        q_filter = Q()
        for token in tokens:
            q_filter &= (
                Q(name__icontains=token) |
                Q(brand__icontains=token) |
                Q(sku__icontains=token) |
                Q(category__name__icontains=token) |
                Q(description__icontains=token)
            )
        products = products.filter(q_filter)

        # Relevance scoring annotation:
        # Exact Name Match (100) > Name Prefix/Contains (50) > Brand Match (30) > Category Match (20) > Description Match (10)
        products = products.annotate(
            relevance_score=Case(
                When(name__iexact=clean_query, then=Value(100)),
                When(name__istartswith=clean_query, then=Value(75)),
                When(name__icontains=clean_query, then=Value(50)),
                When(brand__icontains=clean_query, then=Value(30)),
                When(category__name__icontains=clean_query, then=Value(20)),
                default=Value(10),
                output_field=IntegerField(),
            )
        )

    # Faceted filters
    if category_slug:
        cat = Category.objects.filter(slug=category_slug.strip(), is_active=True).first()
        if cat:
            sub_ids = list(cat.subcategories.values_list("id", flat=True))
            products = products.filter(category_id__in=[cat.id] + sub_ids)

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

    # Sorting
    if sort_by == "price_asc":
        products = products.order_by("discount_price", "base_price")
    elif sort_by == "price_desc":
        products = products.order_by("-discount_price", "-base_price")
    elif sort_by == "rating":
        products = products.order_by("-average_rating", "-total_reviews")
    elif sort_by == "newest":
        products = products.order_by("-created_at")
    elif clean_query and hasattr(products, "relevance_score"):
        products = products.order_by("-relevance_score", "-average_rating")
    else:
        products = products.order_by("-created_at")

    return products


def get_search_autocomplete(query: str, limit: int = 5) -> Dict[str, Any]:
    """
    Returns instant autocomplete suggestions for products, categories, and brands.
    """
    clean = query.strip()
    if not clean or len(clean) < 2:
        return {"products": [], "categories": [], "brands": []}

    # 1. Matching products
    prods = Product.objects.filter(
        is_active=True,
        name__icontains=clean
    ).select_related("category").prefetch_related("images")[:limit]

    products_data = []
    for p in prods:
        img_url = p.primary_image.image.url if p.primary_image and p.primary_image.image else ""
        products_data.append({
            "id": p.id,
            "name": p.name,
            "slug": p.slug,
            "brand": p.brand,
            "category_name": p.category.name if p.category else "",
            "price": float(p.effective_price),
            "image": img_url,
        })

    # 2. Matching categories
    cats = Category.objects.filter(
        is_active=True,
        name__icontains=clean
    )[:3]
    categories_data = [{"name": c.name, "slug": c.slug} for c in cats]

    # 3. Matching brands
    matching_brands = list(
        Product.objects.filter(
            is_active=True,
            brand__icontains=clean
        ).order_by("brand").values_list("brand", flat=True).distinct()[:3]
    )

    return {
        "products": products_data,
        "categories": categories_data,
        "brands": matching_brands,
    }


def get_trending_search_queries(limit: int = 6) -> List[str]:
    """
    Computes top trending search queries from the past 7 days.
    """
    cutoff = timezone.now() - timedelta(days=7)
    trending = list(
        SearchQueryLog.objects.filter(
            searched_at__gte=cutoff,
            results_count__gt=0,
        ).values("query").annotate(
            searches=Count("id")
        ).order_by("-searches").values_list("query", flat=True)[:limit]
    )
    if not trending:
        trending = ["Wireless Headphones", "Mechanical Keyboard", "Gaming Mouse", "Laptop", "Smart Watch"]
    return trending


def get_search_facets(query: str) -> Dict[str, Any]:
    """
    Computes available category and brand facets with item counts for a given search query.
    """
    base_qs = Product.objects.filter(is_active=True)
    if query:
        clean = query.strip()
        base_qs = base_qs.filter(
            Q(name__icontains=clean) | Q(brand__icontains=clean) | Q(category__name__icontains=clean)
        )

    category_facets = list(
        base_qs.values("category__name", "category__slug").annotate(
            count=Count("id")
        ).order_by("-count")[:8]
    )

    brand_facets = list(
        base_qs.values("brand").annotate(
            count=Count("id")
        ).order_by("-count")[:8]
    )

    return {
        "categories": category_facets,
        "brands": brand_facets,
    }
