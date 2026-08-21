from django.urls import path
from apps.accounts import views
from apps.accounts import api_views

app_name = "accounts"

urlpatterns = [
    # Web UI Routes
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    
    # Address Management
    path("addresses/", views.AddressListView.as_view(), name="address_list"),
    path("addresses/add/", views.AddressCreateView.as_view(), name="address_add"),
    path("addresses/<int:pk>/edit/", views.AddressUpdateView.as_view(), name="address_edit"),
    path("addresses/<int:pk>/delete/", views.AddressDeleteView.as_view(), name="address_delete"),
    path("addresses/<int:pk>/set-default/", views.SetDefaultAddressView.as_view(), name="address_set_default"),

    # REST API Routes
    path("api/auth/register/", api_views.APIRegisterView.as_view(), name="api_register"),
    path("api/auth/login/", api_views.APILoginView.as_view(), name="api_login"),
    path("api/auth/logout/", api_views.APILogoutView.as_view(), name="api_logout"),
    path("api/auth/profile/", api_views.APIUserProfileView.as_view(), name="api_profile"),
    path("api/addresses/", api_views.APIAddressListCreateView.as_view(), name="api_address_list_create"),
    path("api/addresses/<int:pk>/", api_views.APIAddressDetailView.as_view(), name="api_address_detail"),
]
