from rest_framework import serializers

class PlatformKpiSerializer(serializers.Serializer):
    gross_gmv = serializers.DecimalField(max_digits=14, decimal_places=2)
    platform_commission = serializers.DecimalField(max_digits=14, decimal_places=2)
    vendor_payouts = serializers.DecimalField(max_digits=14, decimal_places=2)
    total_orders = serializers.IntegerField()
    total_suborders = serializers.IntegerField()
    delivered_orders = serializers.IntegerField()
    cancelled_orders = serializers.IntegerField()
    total_customers = serializers.IntegerField()
    total_vendors = serializers.IntegerField()
    pending_vendor_applications = serializers.IntegerField()
    total_products = serializers.IntegerField()
    total_reviews = serializers.IntegerField()


class VendorLeaderboardSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    store_name = serializers.CharField()
    slug = serializers.CharField()
    commission_percentage = serializers.DecimalField(max_digits=5, decimal_places=2)
    gmv = serializers.DecimalField(max_digits=14, decimal_places=2)
    commission = serializers.DecimalField(max_digits=14, decimal_places=2)
    completed_orders = serializers.IntegerField()
    total_products = serializers.IntegerField()


class CategoryRevenueSerializer(serializers.Serializer):
    name = serializers.CharField()
    slug = serializers.CharField()
    revenue = serializers.DecimalField(max_digits=14, decimal_places=2)
    units_sold = serializers.IntegerField()
