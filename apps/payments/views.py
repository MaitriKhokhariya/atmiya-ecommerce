import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import JsonResponse

from apps.orders.models import Order
from apps.payments.models import Payment
from apps.payments.services import (
    initialize_payment,
    verify_and_confirm_payment,
    handle_payment_failure,
)

class PaymentProcessView(LoginRequiredMixin, View):
    """
    Payment gateway orchestrator:
    - Initiates payment with selected provider (Razorpay / Stripe / COD)
    - Renders seamless mock/live checkout interface
    """
    template_name = "payments/payment_process.html"

    def get(self, request, order_number, *args, **kwargs):
        order = get_object_or_404(Order, order_number=order_number, user=request.user)

        if order.payment_status == Order.PaymentStatus.PAID:
            messages.info(request, _("This order has already been paid for."))
            return redirect("orders:order_confirmation", order_number=order.order_number)

        payment = initialize_payment(order=order, payment_method=order.payment_method)

        return render(request, self.template_name, {
            "order": order,
            "payment": payment,
        })

    def post(self, request, order_number, *args, **kwargs):
        order = get_object_or_404(Order, order_number=order_number, user=request.user)
        action = request.POST.get("action", "success")

        if action == "success":
            tx_id = request.POST.get("transaction_id") or f"pay_{uuid.uuid4().hex[:12]}"
            verify_and_confirm_payment(
                order=order,
                transaction_id=tx_id,
                gateway_order_id=order.payment.gateway_order_id if hasattr(order, "payment") else "",
                raw_response={"status": "simulated_success", "method": order.payment_method},
            )
            messages.success(request, _("Payment of ₹{} completed successfully!").format(order.grand_total))
            return redirect("orders:order_confirmation", order_number=order.order_number)
        else:
            reason = request.POST.get("error_message", "Transaction was declined by issuing bank")
            handle_payment_failure(order=order, error_message=reason)
            messages.error(request, _("Payment Failed: {}").format(reason))
            return redirect("orders:order_detail", order_number=order.order_number)
