from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import Address
from apps.accounts.selectors import get_user_addresses, get_default_shipping_address
from apps.vendors.selectors import get_vendor_by_user
from apps.cart.services import get_or_create_cart
from apps.cart.selectors import get_cart_items
from apps.orders.models import Order, SubOrder
from apps.orders.selectors import (
    get_user_orders,
    get_order_by_number,
    get_vendor_suborders,
    get_suborder_by_number,
)
from apps.orders.services import (
    create_order_from_cart,
    update_suborder_status,
    cancel_order,
)

class CheckoutView(LoginRequiredMixin, View):
    """
    Amazon-style unified checkout page:
    - Step 1: Select or add delivery address
    - Step 2: Select payment method (COD, Online)
    - Step 3: Review items, vendor delivery batches, and order summary
    """
    template_name = "orders/checkout.html"

    def get(self, request, *args, **kwargs):
        cart = get_or_create_cart(user=request.user)
        items = get_cart_items(cart)

        if not items:
            messages.warning(request, _("Your cart is empty. Please add items before checking out."))
            return redirect("cart:cart_detail")

        addresses = get_user_addresses(request.user)
        default_address = get_default_shipping_address(request.user)

        context = {
            "cart": cart,
            "items": items,
            "addresses": addresses,
            "default_address": default_address,
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        cart = get_or_create_cart(user=request.user)
        address_id = request.POST.get("shipping_address_id")
        payment_method = request.POST.get("payment_method", Order.PaymentMethod.COD)
        notes = request.POST.get("customer_notes", "")

        if not address_id:
            messages.error(request, _("Please select a delivery address to proceed."))
            return redirect("orders:checkout")

        shipping_address = get_object_or_404(Address, id=address_id, user=request.user)

        try:
            order = create_order_from_cart(
                user=request.user,
                cart=cart,
                shipping_address=shipping_address,
                payment_method=payment_method,
                customer_notes=notes,
            )
            if payment_method != Order.PaymentMethod.COD:
                return redirect("payments:payment_process", order_number=order.order_number)

            messages.success(request, _("Thank you! Your order has been placed successfully."))
            return redirect("orders:order_confirmation", order_number=order.order_number)
        except Exception as e:
            messages.error(request, str(e))
            return redirect("orders:checkout")


class OrderConfirmationView(LoginRequiredMixin, View):
    """
    Post-purchase order confirmation & receipt screen.
    """
    template_name = "orders/order_confirmation.html"

    def get(self, request, order_number, *args, **kwargs):
        order = get_order_by_number(order_number=order_number, user=request.user)
        if not order:
            messages.error(request, _("Order not found."))
            return redirect("orders:order_history")

        return render(request, self.template_name, {"order": order})


class OrderHistoryView(LoginRequiredMixin, View):
    """
    Customer 'Returns & Orders' page.
    """
    template_name = "orders/order_history.html"

    def get(self, request, *args, **kwargs):
        orders = get_user_orders(request.user)
        return render(request, self.template_name, {"orders": orders})


class OrderDetailView(LoginRequiredMixin, View):
    """
    Customer detailed invoice and shipment tracker.
    """
    template_name = "orders/order_detail.html"

    def get(self, request, order_number, *args, **kwargs):
        order = get_order_by_number(order_number=order_number, user=request.user)
        if not order:
            messages.error(request, _("Order not found."))
            return redirect("orders:order_history")

        return render(request, self.template_name, {"order": order})


class CancelOrderView(LoginRequiredMixin, View):
    """
    Customer cancel order endpoint.
    """
    def post(self, request, order_number, *args, **kwargs):
        order = get_order_by_number(order_number=order_number, user=request.user)
        if not order:
            messages.error(request, _("Order not found."))
            return redirect("orders:order_history")

        reason = request.POST.get("reason", "Cancelled by customer")
        try:
            cancel_order(order=order, cancelled_by=request.user, reason=reason)
            messages.info(request, _("Order {} has been cancelled.").format(order.order_number))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("orders:order_detail", order_number=order.order_number)


class VendorSubOrdersListView(LoginRequiredMixin, View):
    """
    Vendor portal view for managing and fulfilling store orders.
    """
    template_name = "orders/vendor_suborders_list.html"

    def get(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            messages.warning(request, _("You must have an active vendor profile to manage seller orders."))
            return redirect("vendors:apply")

        status_filter = request.GET.get("status")
        sub_orders = get_vendor_suborders(vendor=vendor, status=status_filter)

        context = {
            "vendor": vendor,
            "sub_orders": sub_orders,
            "status_filter": status_filter,
            "statuses": SubOrder.SubOrderStatus.choices,
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        vendor = get_vendor_by_user(request.user)
        if not vendor:
            return redirect("vendors:apply")

        sub_order_id = request.POST.get("sub_order_id")
        new_status = request.POST.get("new_status")
        courier = request.POST.get("courier_partner", "")
        tracking = request.POST.get("tracking_number", "")
        notes = request.POST.get("notes", "")

        sub_order = get_object_or_404(SubOrder, id=sub_order_id, vendor=vendor)

        try:
            update_suborder_status(
                sub_order_id=sub_order.id,
                new_status=new_status,
                changed_by=request.user,
                notes=notes,
                courier_partner=courier,
                tracking_number=tracking,
            )
            messages.success(request, _("Sub-order {} updated to {}.").format(sub_order.sub_order_number, new_status))
        except Exception as e:
            messages.error(request, str(e))

        return redirect("orders:vendor_suborders_list")
