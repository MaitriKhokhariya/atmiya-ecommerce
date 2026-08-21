from django.urls import path
from apps.search import views
from apps.search import api_views

app_name = "search"

urlpatterns = [
    # Full search results view
    path("", views.SearchResultsView.as_view(), name="results"),

    # REST APIs
    path("api/autocomplete/", api_views.APIAutocompleteView.as_view(), name="api_autocomplete"),
    path("api/trending/", api_views.APITrendingSearchView.as_view(), name="api_trending"),
]
