from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import View, ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.http import JsonResponse, HttpResponseRedirect
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User, Address
from apps.accounts.forms import (
    CustomerRegistrationForm,
    VendorRegistrationForm,
    LoginForm,
    UserProfileForm,
    AddressForm,
)
from apps.accounts.services import (
    register_user,
    update_user_profile,
    create_user_address,
    update_user_address,
    delete_user_address,
    set_default_address,
)
from apps.accounts.selectors import (
    get_user_addresses,
    get_default_shipping_address,
    get_default_billing_address,
)

class RegisterView(View):
    """
    Handles registration for both regular customers and prospective vendors.
    """
    template_name = "accounts/register.html"

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:profile")
        role = request.GET.get("role", "customer")
        form = VendorRegistrationForm() if role == "vendor" else CustomerRegistrationForm()
        return render(request, self.template_name, {"form": form, "role": role})

    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:profile")

        role_param = request.POST.get("role", "customer")
        is_vendor = role_param == "vendor"
        form = VendorRegistrationForm(request.POST) if is_vendor else CustomerRegistrationForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]
            first_name = form.cleaned_data["first_name"]
            last_name = form.cleaned_data["last_name"]
            phone_number = form.cleaned_data.get("phone_number", "")
            role = User.Role.VENDOR if is_vendor else User.Role.CUSTOMER

            user = register_user(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role=role,
                phone_number=phone_number,
            )

            # Auto-login after registration
            login(request, user, backend="apps.accounts.backends.EmailAuthBackend")

            if is_vendor:
                messages.success(
                    request,
                    _("Welcome to Atmiya! Your vendor account has been created. Please complete your store setup.")
                )
                return redirect("accounts:profile")
            else:
                messages.success(
                    request,
                    _("Welcome to Atmiya, {}! Your account was successfully created.").format(user.first_name)
                )
                return redirect("accounts:profile")

        return render(request, self.template_name, {"form": form, "role": role_param})


class LoginView(View):
    """
    Email-based authentication view supporting 'Remember Me' and redirect URLs.
    """
    template_name = "accounts/login.html"

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:profile")
        form = LoginForm(request=request)
        next_url = request.GET.get("next", "")
        return render(request, self.template_name, {"form": form, "next": next_url})

    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:profile")

        form = LoginForm(request=request, data=request.POST)
        next_url = request.POST.get("next") or request.GET.get("next", "")

        if form.is_valid():
            user = form.get_user()
            remember_me = form.cleaned_data.get("remember_me", False)

            login(request, user, backend="apps.accounts.backends.EmailAuthBackend")

            if not remember_me:
                # Session expires on browser close
                request.session.set_expiry(0)
            else:
                # 30 days expiry
                request.session.set_expiry(60 * 60 * 24 * 30)

            messages.success(request, _("Welcome back, {}!").format(user.first_name or user.email))
            
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect("accounts:profile")

        return render(request, self.template_name, {"form": form, "next": next_url})


class LogoutView(View):
    """
    Logs out user and redirects to login with flash notice.
    """
    def get(self, request, *args, **kwargs):
        return self.post(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        logout(request)
        messages.info(request, _("You have been signed out successfully."))
        return redirect("accounts:login")


class ProfileView(LoginRequiredMixin, View):
    """
    Dashboard home for the logged-in user displaying orders, stats, and profile details.
    """
    template_name = "accounts/profile.html"

    def get(self, request, *args, **kwargs):
        user = request.user
        form = UserProfileForm(instance=user)
        addresses = get_user_addresses(user)[:3]
        default_shipping = get_default_shipping_address(user)
        
        context = {
            "user": user,
            "form": form,
            "addresses": addresses,
            "default_shipping": default_shipping,
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        user = request.user
        form = UserProfileForm(request.POST, request.FILES, instance=user)

        if form.is_valid():
            update_user_profile(
                user=user,
                first_name=form.cleaned_data["first_name"],
                last_name=form.cleaned_data["last_name"],
                phone_number=form.cleaned_data["phone_number"],
                avatar=form.cleaned_data.get("avatar"),
            )
            messages.success(request, _("Your profile details have been updated successfully."))
            return redirect("accounts:profile")

        addresses = get_user_addresses(user)[:3]
        default_shipping = get_default_shipping_address(user)
        return render(request, self.template_name, {
            "user": user,
            "form": form,
            "addresses": addresses,
            "default_shipping": default_shipping,
        })


class AddressListView(LoginRequiredMixin, ListView):
    """
    Displays all saved addresses for the authenticated user.
    """
    template_name = "accounts/address_list.html"
    context_object_name = "addresses"

    def get_queryset(self):
        return get_user_addresses(self.request.user)


class AddressCreateView(LoginRequiredMixin, View):
    """
    Add a new shipping or billing address.
    """
    template_name = "accounts/address_form.html"

    def get(self, request, *args, **kwargs):
        form = AddressForm(initial={"country": "India"})
        return render(request, self.template_name, {"form": form, "action": "Add"})

    def post(self, request, *args, **kwargs):
        form = AddressForm(request.POST)
        if form.is_valid():
            create_user_address(
                user=request.user,
                full_name=form.cleaned_data["full_name"],
                phone_number=form.cleaned_data["phone_number"],
                address_line_1=form.cleaned_data["address_line_1"],
                address_line_2=form.cleaned_data.get("address_line_2", ""),
                landmark=form.cleaned_data.get("landmark", ""),
                city=form.cleaned_data["city"],
                state=form.cleaned_data["state"],
                postal_code=form.cleaned_data["postal_code"],
                country=form.cleaned_data.get("country", "India"),
                address_type=form.cleaned_data["address_type"],
                is_default=form.cleaned_data.get("is_default", False),
            )
            messages.success(request, _("New address added successfully."))
            return redirect("accounts:address_list")
        return render(request, self.template_name, {"form": form, "action": "Add"})


class AddressUpdateView(LoginRequiredMixin, View):
    """
    Edit an existing address belonging to the user.
    """
    template_name = "accounts/address_form.html"

    def get(self, request, pk, *args, **kwargs):
        address = get_object_or_404(Address, pk=pk, user=request.user)
        form = AddressForm(instance=address)
        return render(request, self.template_name, {"form": form, "action": "Edit", "address": address})

    def post(self, request, pk, *args, **kwargs):
        address = get_object_or_404(Address, pk=pk, user=request.user)
        form = AddressForm(request.POST, instance=address)
        if form.is_valid():
            update_user_address(
                address=address,
                full_name=form.cleaned_data["full_name"],
                phone_number=form.cleaned_data["phone_number"],
                address_line_1=form.cleaned_data["address_line_1"],
                address_line_2=form.cleaned_data.get("address_line_2", ""),
                landmark=form.cleaned_data.get("landmark", ""),
                city=form.cleaned_data["city"],
                state=form.cleaned_data["state"],
                postal_code=form.cleaned_data["postal_code"],
                country=form.cleaned_data.get("country", "India"),
                address_type=form.cleaned_data["address_type"],
                is_default=form.cleaned_data.get("is_default", False),
            )
            messages.success(request, _("Address updated successfully."))
            return redirect("accounts:address_list")
        return render(request, self.template_name, {"form": form, "action": "Edit", "address": address})


class AddressDeleteView(LoginRequiredMixin, View):
    """
    Delete an address.
    """
    def post(self, request, pk, *args, **kwargs):
        address = get_object_or_404(Address, pk=pk, user=request.user)
        delete_user_address(address=address)
        messages.success(request, _("Address removed."))
        return redirect("accounts:address_list")


class SetDefaultAddressView(LoginRequiredMixin, View):
    """
    Endpoint to switch default status for an address.
    """
    def post(self, request, pk, *args, **kwargs):
        try:
            set_default_address(user=request.user, address_id=pk)
            messages.success(request, _("Default address updated."))
        except Address.DoesNotExist:
            messages.error(request, _("Address not found."))
        return redirect("accounts:address_list")
