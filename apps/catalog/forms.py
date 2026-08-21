from django import forms
from django.utils.translation import gettext_lazy as _
from apps.catalog.models import Product, ProductVariant, ProductImage, Category

class ProductForm(forms.ModelForm):
    primary_image = forms.ImageField(required=False, widget=forms.FileInput(attrs={"class": "form-control"}))

    class Meta:
        model = Product
        fields = [
            "category",
            "name",
            "sku",
            "brand",
            "description",
            "base_price",
            "discount_price",
            "tax_percentage",
            "has_variants",
            "stock",
            "is_active",
            "is_featured",
        ]
        widgets = {
            "category": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Apple MacBook Pro 16 M3 Max"}),
            "sku": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. APPL-MBP16-M3"}),
            "brand": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Apple"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 5}),
            "base_price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "placeholder": "249900.00"}),
            "discount_price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "placeholder": "229900.00 (Optional)"}),
            "tax_percentage": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "stock": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "has_variants": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_featured": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        base_price = cleaned_data.get("base_price")
        discount_price = cleaned_data.get("discount_price")

        if base_price and discount_price and discount_price >= base_price:
            self.add_error("discount_price", _("Discount price must be less than base M.R.P. price."))

        return cleaned_data


class ProductVariantForm(forms.ModelForm):
    class Meta:
        model = ProductVariant
        fields = [
            "name",
            "sku",
            "price",
            "discount_price",
            "stock",
            "color",
            "size",
            "weight_kg",
            "image",
            "is_active",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Space Black / 36GB Unified Memory"}),
            "sku": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. APPL-MBP16-BLK-36"}),
            "price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "discount_price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "stock": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "color": forms.TextInput(attrs={"class": "form-control"}),
            "size": forms.TextInput(attrs={"class": "form-control"}),
            "weight_kg": forms.NumberInput(attrs={"class": "form-control", "step": "0.001"}),
            "image": forms.FileInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = ["image", "alt_text", "is_primary"]
        widgets = {
            "image": forms.FileInput(attrs={"class": "form-control"}),
            "alt_text": forms.TextInput(attrs={"class": "form-control", "placeholder": "Image description"}),
            "is_primary": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
