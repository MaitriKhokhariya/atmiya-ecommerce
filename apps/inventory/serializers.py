from rest_framework import serializers
from apps.inventory.models import Inventory, StockTransaction

class StockTransactionSerializer(serializers.ModelSerializer):
    transaction_type_display = serializers.CharField(source="get_transaction_type_display", read_only=True)

    class Meta:
        model = StockTransaction
        fields = [
            "id",
            "transaction_type",
            "transaction_type_display",
            "quantity",
            "reference_id",
            "balance_after",
            "notes",
            "created_at",
        ]


class InventorySerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    variant_name = serializers.CharField(source="variant.name", read_only=True, default=None)
    vendor_store_name = serializers.CharField(source="vendor.store_name", read_only=True)
    total_stock = serializers.IntegerField(read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    is_out_of_stock = serializers.BooleanField(read_only=True)
    transactions = StockTransactionSerializer(many=True, read_only=True)

    class Meta:
        model = Inventory
        fields = [
            "id",
            "sku",
            "product",
            "product_name",
            "variant",
            "variant_name",
            "vendor",
            "vendor_store_name",
            "quantity_available",
            "quantity_reserved",
            "quantity_sold",
            "total_stock",
            "low_stock_threshold",
            "is_low_stock",
            "is_out_of_stock",
            "transactions",
            "updated_at",
        ]
        read_only_fields = ["id", "quantity_reserved", "quantity_sold", "updated_at"]


class RestockSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)
    reference_id = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
