from django import forms
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from apps.accounts.models import User, Address

class CustomerRegistrationForm(forms.Form):
    first_name = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "First name", "class": "form-control"})
    )
    last_name = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "Last name", "class": "form-control"})
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"placeholder": "name@example.com", "class": "form-control"})
    )
    phone_number = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "e.g. +91 9876543210", "class": "form-control"})
    )
    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={"placeholder": "At least 8 characters", "class": "form-control"}),
        min_length=8
    )
    confirm_password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={"placeholder": "Re-enter password", "class": "form-control"})
    )
    terms = forms.BooleanField(
        required=True,
        error_messages={"required": _("You must agree to the Terms of Service to continue.")},
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"})
    )

    def clean_email(self):
        email = self.cleaned_data.get("email", "").lower().strip()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(_("An account with this email address already exists."))
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error("confirm_password", _("Passwords do not match."))
        return cleaned_data


class VendorRegistrationForm(CustomerRegistrationForm):
    """
    Registration form for prospective marketplace vendors.
    """
    store_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "e.g. Apex Electronics", "class": "form-control"}),
        help_text=_("The public name of your storefront.")
    )


class LoginForm(forms.Form):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"placeholder": "name@example.com", "class": "form-control", "autocomplete": "email"})
    )
    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={"placeholder": "Your password", "class": "form-control", "autocomplete": "current-password"})
    )
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"})
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        email = self.cleaned_data.get("email")
        password = self.cleaned_data.get("password")

        if email and password:
            self.user_cache = authenticate(self.request, email=email, password=password)
            if self.user_cache is None:
                raise ValidationError(_("Invalid email address or password."))
            elif not self.user_cache.is_active:
                raise ValidationError(_("This account is currently disabled. Please contact support."))

        return self.cleaned_data

    def get_user(self):
        return self.user_cache


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone_number", "avatar"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "avatar": forms.FileInput(attrs={"class": "form-control"}),
        }


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = [
            "full_name",
            "phone_number",
            "address_line_1",
            "address_line_2",
            "landmark",
            "city",
            "state",
            "postal_code",
            "country",
            "address_type",
            "is_default",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Full name"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "10-digit mobile number"}),
            "address_line_1": forms.TextInput(attrs={"class": "form-control", "placeholder": "Flat, House no., Building, Company"}),
            "address_line_2": forms.TextInput(attrs={"class": "form-control", "placeholder": "Area, Street, Sector, Village"}),
            "landmark": forms.TextInput(attrs={"class": "form-control", "placeholder": "E.g. near Apollo hospital"}),
            "city": forms.TextInput(attrs={"class": "form-control", "placeholder": "Town/City"}),
            "state": forms.TextInput(attrs={"class": "form-control", "placeholder": "State"}),
            "postal_code": forms.TextInput(attrs={"class": "form-control", "placeholder": "6-digit PIN code"}),
            "country": forms.TextInput(attrs={"class": "form-control", "readonly": "readonly"}),
            "address_type": forms.Select(attrs={"class": "form-select"}),
            "is_default": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
