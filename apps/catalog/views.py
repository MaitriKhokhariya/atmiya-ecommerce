from decimal import Decimal
from django.shortcuts import render, get_object_or_404
from django.views.generic import View, ListView, DetailView
from django.core.paginator import Paginator

from apps.vendors.selectors import get_approved_vendors
from apps.catalog.models import Category, Product
from apps.catalog.selectors import (
    get_active_products,
    get_featured_products,
    get_product_by_slug,
    get_root_categories,
    get_all_categories,
    get_category_by_slug,
    filter_products,
)

from apps.recommendations.services import record_product_view
from apps.recommendations.selectors import (
    get_frequently_bought_together,
    get_recommended_for_user,
    get_similar_products,
)

class HomeView(View):
    """
    Marketplace Home: Category navigation, Hero banner, Featured showcase,
    AI Personalized Recommendations, and Top Verified Vendors.
    """
    template_name = "catalog/home.html"

    def get(self, request, *args, **kwargs):
        root_categories = get_root_categories()
        featured_products = get_featured_products(limit=8)
        trending_products = get_active_products().order_by("-average_rating", "-total_reviews")[:8]
        deals = get_active_products().filter(discount_price__isnull=False).order_by("-discount_price")[:6]
        top_vendors = get_approved_vendors()[:6]

        session_key = request.session.session_key
        if not session_key:
            request.session.save()
            session_key = request.session.session_key

        recommended_for_you = get_recommended_for_user(
            user=request.user if request.user.is_authenticated else None,
            session_key=session_key,
            limit=6
        )

        context = {
            "root_categories": root_categories,
            "featured_products": featured_products,
            "trending_products": trending_products,
            "deals": deals,
            "top_vendors": top_vendors,
            "recommended_for_you": recommended_for_you,
        }
        return render(request, self.template_name, context)


class ProductListView(View):
    """
    Faceted product catalog browser with multi-filter sidebar (Category, Brand, Price, Sorting).
    """
    template_name = "catalog/product_list.html"
    paginate_by = 12

    def get(self, request, *args, **kwargs):
        category_slug = request.GET.get("category")
        brand = request.GET.get("brand")
        sort_by = request.GET.get("sort", "newest")
        query = request.GET.get("q")
        
        min_price_param = request.GET.get("min_price")
        max_price_param = request.GET.get("max_price")
        
        min_price = Decimal(min_price_param) if min_price_param and min_price_param.isdigit() else None
        max_price = Decimal(max_price_param) if max_price_param and max_price_param.isdigit() else None

        products_qs = filter_products(
            category_slug=category_slug,
            brand=brand,
            min_price=min_price,
            max_price=max_price,
            sort_by=sort_by,
            query=query,
        )

        paginator = Paginator(products_qs, self.paginate_by)
        page_number = request.GET.get("page")
        page_obj = paginator.get_page(page_number)

        categories = get_all_categories()
        brands = Product.objects.filter(is_active=True).values_list("brand", flat=True).distinct()[:15]
        active_category = get_category_by_slug(category_slug) if category_slug else None

        context = {
            "products": page_obj,
            "page_obj": page_obj,
            "categories": categories,
            "brands": brands,
            "active_category": active_category,
            "selected_category": category_slug,
            "selected_brand": brand,
            "selected_sort": sort_by,
            "min_price": min_price_param,
            "max_price": max_price_param,
            "query": query,
        }
        return render(request, self.template_name, context)


from apps.reviews.selectors import (
    get_approved_reviews_for_product,
    get_rating_breakdown,
    get_user_review_for_product,
)
from apps.reviews.services import check_verified_purchase

class ProductDetailView(View):
    """
    Complete product showcase page with dynamic gallery, variant selector,
    real-time price updates, vendor credibility information, customer reviews,
    and Amazon-style 'Frequently Bought Together' bundles.
    """
    template_name = "catalog/product_detail.html"

    def get(self, request, slug, *args, **kwargs):
        product = get_object_or_404(
            Product.objects.select_related("category", "vendor__user").prefetch_related("images", "variants"),
            slug=slug,
            is_active=True,
        )

        session_key = request.session.session_key
        if not session_key:
            request.session.save()
            session_key = request.session.session_key

        # Record AI view log
        record_product_view(
            product=product,
            user=request.user if request.user.is_authenticated else None,
            session_key=session_key,
        )

        frequently_bought_together = get_frequently_bought_together(product=product, limit=2)
        related_products = get_similar_products(product=product, limit=4)
        reviews = get_approved_reviews_for_product(product)
        rating_breakdown = get_rating_breakdown(product)
        user_review = get_user_review_for_product(request.user, product)
        is_verified = check_verified_purchase(user=request.user, product=product)

        context = {
            "product": product,
            "frequently_bought_together": frequently_bought_together,
            "related_products": related_products,
            "reviews": reviews,
            "rating_breakdown": rating_breakdown,
            "user_review": user_review,
            "is_verified_buyer": is_verified,
        }
        return render(request, self.template_name, context)
