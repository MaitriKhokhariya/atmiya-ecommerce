from django.urls import path
from apps.catalog import views
from apps.catalog import api_views

app_name = "catalog"

urlpatterns = [
    # Web UI
    path("", views.HomeView.as_view(), name="home"),
    path("products/", views.ProductListView.as_view(), name="product_list"),
    path("products/<slug:slug>/", views.ProductDetailView.as_view(), name="product_detail"),

    # REST APIs
    path("api/categories/", api_views.APICategoryListView.as_view(), name="api_category_list"),
    path("api/products/", api_views.APIProductListView.as_view(), name="api_product_list"),
    path("api/products/<slug:slug>/", api_views.APIProductDetailView.as_view(), name="api_product_detail"),
]
