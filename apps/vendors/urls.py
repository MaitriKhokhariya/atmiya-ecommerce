from django.urls import path
from apps.vendors import views
from apps.vendors import api_views

app_name = "vendors"

urlpatterns = [
    # Web UI
    path("apply/", views.VendorApplyView.as_view(), name="apply"),
    path("status/", views.VendorOnboardingStatusView.as_view(), name="status"),
    path("dashboard/", views.VendorDashboardView.as_view(), name="dashboard"),
    path("products/", views.VendorProductsManageView.as_view(), name="products_manage"),
    path("products/create/", views.VendorProductCreateView.as_view(), name="product_create"),
    path("products/<int:product_id>/toggle/", views.VendorProductToggleActiveView.as_view(), name="product_toggle"),
    path("products/<int:product_id>/images/", views.VendorProductImagesManageView.as_view(), name="product_images"),
    path("images/<int:image_id>/delete/", views.VendorProductImageDeleteView.as_view(), name="product_image_delete"),
    path("settings/", views.VendorSettingsView.as_view(), name="settings"),
    path("stores/", views.VendorPublicStoreListView.as_view(), name="store_list"),
    path("stores/<slug:slug>/", views.VendorPublicStoreDetailView.as_view(), name="store_detail"),

    # REST APIs
    path("api/vendors/", api_views.APIVendorListView.as_view(), name="api_vendor_list"),
    path("api/vendors/apply/", api_views.APIVendorApplyView.as_view(), name="api_vendor_apply"),
    path("api/vendors/me/", api_views.APIVendorMeView.as_view(), name="api_vendor_me"),
    path("api/vendors/analytics/", api_views.APIVendorAnalyticsView.as_view(), name="api_vendor_analytics"),
    path("api/vendors/<slug:slug>/", api_views.APIVendorDetailView.as_view(), name="api_vendor_detail"),
]
