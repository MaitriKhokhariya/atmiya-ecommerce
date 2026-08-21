from django.urls import path
from apps.promotions import views
from apps.promotions import api_views

app_name = "promotions"

urlpatterns = [
    # Web UI
    path("deals/", views.CouponDealsView.as_view(), name="coupon_deals"),
    path("apply/", views.ApplyCouponView.as_view(), name="apply_coupon"),
    path("remove/", views.RemoveCouponView.as_view(), name="remove_coupon"),

    # REST APIs
    path("api/coupons/", api_views.APICouponListView.as_view(), name="api_coupon_list"),
    path("api/coupons/apply/", api_views.APIApplyCouponView.as_view(), name="api_apply_coupon"),
    path("api/coupons/remove/", api_views.APIRemoveCouponView.as_view(), name="api_remove_coupon"),
]
