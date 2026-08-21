from decimal import Decimal
from django.shortcuts import render
from django.views.generic import View
from django.core.paginator import Paginator

from apps.search.selectors import (
    search_products,
    get_search_facets,
    get_trending_search_queries,
)
from apps.search.services import log_search_query

class SearchResultsView(View):
    """
    Amazon-style full-text search results page with multi-faceted filtering (categories, brands, prices),
    relevance scoring, and query logging.
    """
    template_name = "search/results.html"
    paginate_by = 12

    def get(self, request, *args, **kwargs):
        query = request.GET.get("q", "").strip()
        category_slug = request.GET.get("category")
        brand = request.GET.get("brand")
        sort_by = request.GET.get("sort", "relevance")

        min_price_str = request.GET.get("min_price")
        max_price_str = request.GET.get("max_price")

        min_price = Decimal(min_price_str) if min_price_str and min_price_str.isdigit() else None
        max_price = Decimal(max_price_str) if max_price_str and max_price_str.isdigit() else None

        products_qs = search_products(
            query=query,
            category_slug=category_slug,
            brand=brand,
            min_price=min_price,
            max_price=max_price,
            sort_by=sort_by,
        )

        total_results = products_qs.count()

        # Log search query
        session_key = request.session.session_key
        if not session_key:
            request.session.save()
            session_key = request.session.session_key

        if query:
            log_search_query(
                query=query,
                results_count=total_results,
                user=request.user if request.user.is_authenticated else None,
                session_key=session_key,
            )

        paginator = Paginator(products_qs, self.paginate_by)
        page_number = request.GET.get("page")
        page_obj = paginator.get_page(page_number)

        facets = get_search_facets(query=query)
        trending = get_trending_search_queries(limit=6)

        context = {
            "query": query,
            "products": page_obj,
            "page_obj": page_obj,
            "total_results": total_results,
            "facets": facets,
            "trending": trending,
            "selected_category": category_slug,
            "selected_brand": brand,
            "selected_sort": sort_by,
            "min_price": min_price_str,
            "max_price": max_price_str,
        }
        return render(request, self.template_name, context)
