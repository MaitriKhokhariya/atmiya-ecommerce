from django.urls import path
from apps.reviews import views
from apps.reviews import api_views

app_name = "reviews"

urlpatterns = [
    # Web UI actions
    path("submit/<slug:slug>/", views.CreateReviewView.as_view(), name="submit_review"),
    path("vote/<int:review_id>/", views.VoteHelpfulView.as_view(), name="vote_helpful"),
    path("reply/<int:review_id>/", views.VendorReplyView.as_view(), name="vendor_reply"),

    # REST APIs
    path("api/products/<slug:slug>/reviews/", api_views.APIProductReviewListView.as_view(), name="api_product_reviews"),
    path("api/reviews/create/", api_views.APICreateReviewView.as_view(), name="api_create_review"),
    path("api/reviews/<int:review_id>/helpful/", api_views.APIVoteHelpfulView.as_view(), name="api_vote_helpful"),
    path("api/reviews/<int:review_id>/reply/", api_views.APIVendorReplyView.as_view(), name="api_vendor_reply"),
]
