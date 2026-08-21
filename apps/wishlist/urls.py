from django.urls import path
from apps.wishlist import views
from apps.wishlist import api_views

app_name = "wishlist"

urlpatterns = [
    # Web UI
    path("", views.WishlistDetailView.as_view(), name="wishlist_detail"),
    path("add/<int:product_id>/", views.AddToWishlistView.as_view(), name="wishlist_add"),
    path("remove/<int:product_id>/", views.RemoveFromWishlistView.as_view(), name="wishlist_remove"),
    path("move-to-cart/<int:product_id>/", views.MoveToCartView.as_view(), name="wishlist_move_to_cart"),

    # REST APIs
    path("api/wishlist/", api_views.APIWishlistView.as_view(), name="api_wishlist"),
    path("api/wishlist/add/", api_views.APIWishlistAddView.as_view(), name="api_wishlist_add"),
    path("api/wishlist/remove/<int:product_id>/", api_views.APIWishlistRemoveView.as_view(), name="api_wishlist_remove"),
    path("api/wishlist/move-to-cart/<int:product_id>/", api_views.APIWishlistMoveToCartView.as_view(), name="api_wishlist_move_to_cart"),
]
