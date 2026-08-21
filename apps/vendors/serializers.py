from rest_framework import serializers
from apps.vendors.models import Vendor
from apps.vendors.services import apply_for_vendor

class VendorPublicSerializer(serializers.ModelSerializer):
    """
    Publicly safe representation of an active vendor storefront.
    """
    class Meta:
        model = Vendor
        fields = [
            "id",
            "store_name",
            "slug",
            "description",
            "logo",
            "banner",
            "support_email",
            "support_phone",
            "created_at",
        ]


class VendorPrivateSerializer(serializers.ModelSerializer):
    """
    Full vendor profile visible to store owners and admins.
    """
    class Meta:
        model = Vendor
        fields = [
            "id",
            "store_name",
            "slug",
            "description",
            "logo",
            "banner",
            "support_email",
            "support_phone",
            "business_address",
            "tax_number",
            "business_status",
            "approval_status",
            "commission_percentage",
            "rejection_reason",
            "approved_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id", "slug", "approval_status", "commission_percentage",
            "rejection_reason", "approved_at", "created_at", "updated_at"
        ]


class VendorApplySerializer(serializers.Serializer):
    """
    Input serializer for submitting a vendor application.
    """
    store_name = serializers.CharField(max_length=150)
    description = serializers.CharField(required=False, allow_blank=True)
    support_email = serializers.EmailField()
    support_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    business_address = serializers.CharField()
    tax_number = serializers.CharField(max_length=50, required=False, allow_blank=True)

    def validate_store_name(self, value):
        if Vendor.objects.filter(store_name__iexact=value.strip()).exists():
            raise serializers.ValidationError("A storefront with this name already exists.")
        return value.strip()

    def create(self, validated_data):
        user = self.context["request"].user
        return apply_for_vendor(user=user, **validated_data)
