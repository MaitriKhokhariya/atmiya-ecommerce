from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from apps.common.views import (
    HealthCheckView,
    custom_bad_request,
    custom_permission_denied,
    custom_page_not_found,
    custom_server_error,
)

urlpatterns = [
    # System Diagnostics & Healthcheck
    path("health/", HealthCheckView.as_view(), name="health_check"),
    path("api/health/", HealthCheckView.as_view(), name="api_health_check"),

    # Django Admin
    path("admin/", admin.site.urls),

    # Accounts & Authentication
    path("accounts/", include("apps.accounts.urls")),

    # Vendors & Storefronts
    path("vendors/", include("apps.vendors.urls")),

    # Inventory System
    path("inventory/", include("apps.inventory.urls")),

    # Shopping Cart & Wishlist
    path("cart/", include("apps.cart.urls")),
    path("wishlist/", include("apps.wishlist.urls")),

    # Coupons & Promotions
    path("promotions/", include("apps.promotions.urls")),

    # Orders & Checkout
    path("orders/", include("apps.orders.urls")),

    # Payment Gateway
    path("payments/", include("apps.payments.urls")),

    # Customer Reviews & Ratings
    path("reviews/", include("apps.reviews.urls")),

    # Platform Analytics & Admin Reporting
    path("analytics/", include("apps.analytics.urls")),

    # AI Recommendations & Personalization Engine
    path("recommendations/", include("apps.recommendations.urls")),

    # Full-Text Search & Autocomplete
    path("s/", include("apps.search.urls")),

    # Product Catalog & Marketplace Home
    path("", include("apps.catalog.urls")),
    
    # OpenAPI 3.0 / Swagger Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

# Custom HTTP Error Handlers
handler400 = "apps.common.views.custom_bad_request"
handler403 = "apps.common.views.custom_permission_denied"
handler404 = "apps.common.views.custom_page_not_found"
handler500 = "apps.common.views.custom_server_error"
