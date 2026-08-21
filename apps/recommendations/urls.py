from django.urls import path
from apps.recommendations import api_views

app_name = "recommendations"

urlpatterns = [
    path("api/recommendations/frequently-bought-together/", api_views.APIFrequentlyBoughtTogetherView.as_view(), name="api_frequently_bought_together"),
    path("api/recommendations/similar/", api_views.APIRelatedProductsView.as_view(), name="api_similar_products"),
    path("api/recommendations/for-you/", api_views.APIRecommendedForYouView.as_view(), name="api_recommended_for_you"),
]
