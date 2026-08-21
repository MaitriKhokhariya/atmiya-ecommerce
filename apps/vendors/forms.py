from django import forms
from django.utils.translation import gettext_lazy as _
from apps.vendors.models import Vendor

class VendorApplicationForm(forms.ModelForm):
    """
    Form used by sellers to register their marketplace storefront.
    """
    class Meta:
        model = Vendor
        fields = [
            "store_name",
            "description",
            "support_email",
            "support_phone",
            "business_address",
            "tax_number",
            "logo",
            "banner",
        ]
        widgets = {
            "store_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Apex Global Electronics"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Describe the types of products you sell, your brand ethos, and warranty policies."}),
            "support_email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "care@apexstore.in"}),
            "support_phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "+91 9876543210"}),
            "business_address": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Plot / Unit No, Commercial Complex, City, State, PIN"}),
            "tax_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "22AAAAA0000A1Z5 (GSTIN / Tax ID)"}),
            "logo": forms.FileInput(attrs={"class": "form-control"}),
            "banner": forms.FileInput(attrs={"class": "form-control"}),
        }

    def clean_store_name(self):
        store_name = self.cleaned_data.get("store_name", "").strip()
        if Vendor.objects.filter(store_name__iexact=store_name).exists():
            raise forms.ValidationError(_("A storefront with this name is already registered."))
        return store_name


class VendorSettingsForm(forms.ModelForm):
    """
    Form used by existing vendors to manage storefront configuration.
    """
    class Meta:
        model = Vendor
        fields = [
            "description",
            "support_email",
            "support_phone",
            "business_address",
            "tax_number",
            "logo",
            "banner",
            "business_status",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "support_email": forms.EmailInput(attrs={"class": "form-control"}),
            "support_phone": forms.TextInput(attrs={"class": "form-control"}),
            "business_address": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "tax_number": forms.TextInput(attrs={"class": "form-control"}),
            "logo": forms.FileInput(attrs={"class": "form-control"}),
            "banner": forms.FileInput(attrs={"class": "form-control"}),
            "business_status": forms.Select(attrs={"class": "form-select"}),
        }


class VendorProductForm(forms.Form):
    """
    Form used by sellers to list and update their catalog products.
    """
    category_id = forms.IntegerField(widget=forms.HiddenInput())
    name = forms.CharField(max_length=255, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Product Name"}))
    brand = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Brand Name"}))
    sku = forms.CharField(max_length=100, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. APX-PRO-01"}))
    description = forms.CharField(widget=forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Describe technical specifications, warranty, etc."}))
    base_price = forms.DecimalField(max_digits=12, decimal_places=2, widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "1499.00"}))
    discount_price = forms.DecimalField(max_digits=12, decimal_places=2, required=False, widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "1199.00"}))
    stock = forms.IntegerField(min_value=0, widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "50"}))
    is_active = forms.BooleanField(required=False, initial=True, widget=forms.CheckboxInput(attrs={"class": "form-check-input"}))

