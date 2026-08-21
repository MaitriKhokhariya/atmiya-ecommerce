from django.urls import path
from apps.inventory import views
from apps.inventory import api_views

app_name = "inventory"

urlpatterns = [
    # Web UI
    path("vendor/stock/", views.VendorInventoryListView.as_view(), name="vendor_inventory_list"),
    path("vendor/stock/<int:pk>/logs/", views.InventoryAuditLogView.as_view(), name="inventory_audit_log"),

    # REST APIs
    path("api/inventory/", api_views.APIVendorInventoryListView.as_view(), name="api_vendor_inventory_list"),
    path("api/inventory/<int:pk>/restock/", api_views.APIRestockInventoryView.as_view(), name="api_inventory_restock"),
]
