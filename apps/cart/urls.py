from django.urls import path
from apps.cart import views
from apps.cart import api_views

app_name = "cart"

urlpatterns = [
    # Web UI
    path("", views.CartDetailView.as_view(), name="cart_detail"),
    path("add/", views.AddToCartView.as_view(), name="cart_add"),
    path("items/<int:item_id>/update/", views.UpdateCartItemView.as_view(), name="cart_item_update"),
    path("items/<int:item_id>/remove/", views.RemoveCartItemView.as_view(), name="cart_item_remove"),
    path("clear/", views.ClearCartView.as_view(), name="cart_clear"),

    # REST APIs
    path("api/cart/", api_views.APICartView.as_view(), name="api_cart"),
    path("api/cart/add/", api_views.APICartAddView.as_view(), name="api_cart_add"),
    path("api/cart/items/<int:item_id>/", api_views.APICartItemUpdateView.as_view(), name="api_cart_item_update"),
]
