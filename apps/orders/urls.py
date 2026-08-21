from django.urls import path
from apps.orders import views
from apps.orders import api_views

app_name = "orders"

urlpatterns = [
    # Customer Web UI
    path("checkout/", views.CheckoutView.as_view(), name="checkout"),
    path("confirmation/<str:order_number>/", views.OrderConfirmationView.as_view(), name="order_confirmation"),
    path("history/", views.OrderHistoryView.as_view(), name="order_history"),
    path("detail/<str:order_number>/", views.OrderDetailView.as_view(), name="order_detail"),
    path("cancel/<str:order_number>/", views.CancelOrderView.as_view(), name="order_cancel"),

    # Vendor Fulfillment UI
    path("vendor/orders/", views.VendorSubOrdersListView.as_view(), name="vendor_suborders_list"),

    # REST APIs
    path("api/orders/", api_views.APIOrderListView.as_view(), name="api_order_list"),
    path("api/orders/checkout/", api_views.APICheckoutView.as_view(), name="api_checkout"),
    path("api/orders/<str:order_number>/", api_views.APIOrderDetailView.as_view(), name="api_order_detail"),
    path("api/vendor/sub-orders/", api_views.APIVendorSubOrderListView.as_view(), name="api_vendor_suborders"),
    path("api/vendor/sub-orders/<str:sub_order_number>/status/", api_views.APIUpdateSubOrderStatusView.as_view(), name="api_update_suborder_status"),
]
