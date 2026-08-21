from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes, inline_serializer
from rest_framework import serializers as drf_serializers

from apps.orders.models import Order
from apps.payments.models import Payment
from apps.payments.serializers import PaymentSerializer, VerifyPaymentRequestSerializer
from apps.payments.services import (
    initialize_payment,
    verify_and_confirm_payment,
    handle_payment_failure,
    process_gateway_webhook,
)

_WEBHOOK_RESPONSE_SCHEMA = inline_serializer(
    name="WebhookReceivedResponse",
    fields={
        "status": drf_serializers.CharField(),
        "is_processed": drf_serializers.BooleanField(),
    },
)

_PAYMENT_INITIATE_REQUEST_SCHEMA = inline_serializer(
    name="InitiatePaymentRequest",
    fields={
        "payment_method": drf_serializers.ChoiceField(
            choices=Payment.PaymentMethod.choices,
            required=False,
        ),
    },
)


class APIInitiatePaymentView(APIView):
    """
    Initialize payment session for an order.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=_PAYMENT_INITIATE_REQUEST_SCHEMA,
        responses={200: PaymentSerializer},
        summary="Initialize payment transaction for an order",
        tags=["payments"],
    )
    def post(self, request, order_number):
        order = get_object_or_404(Order, order_number=order_number, user=request.user)
        payment_method = request.data.get("payment_method", order.payment_method)

        payment = initialize_payment(order=order, payment_method=payment_method)
        return Response(PaymentSerializer(payment).data)


class APIVerifyPaymentView(APIView):
    """
    Verify payment callback and transition order to PAID.
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=VerifyPaymentRequestSerializer,
        responses={200: PaymentSerializer},
        summary="Verify payment transaction and confirm order",
        tags=["payments"],
    )
    def post(self, request):
        serializer = VerifyPaymentRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = get_object_or_404(Order, order_number=serializer.validated_data["order_number"], user=request.user)
        
        payment = verify_and_confirm_payment(
            order=order,
            transaction_id=serializer.validated_data["transaction_id"],
            gateway_order_id=serializer.validated_data.get("gateway_order_id", ""),
            signature=serializer.validated_data.get("signature", ""),
            raw_response=request.data,
        )
        return Response(PaymentSerializer(payment).data)


@method_decorator(csrf_exempt, name="dispatch")
class APIRazorpayWebhookView(APIView):
    """
    Asynchronous webhook handler for Razorpay payment events.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=OpenApiTypes.OBJECT,
        responses={200: _WEBHOOK_RESPONSE_SCHEMA},
        summary="Razorpay asynchronous webhook receiver",
        tags=["payments"],
    )
    def post(self, request):
        event_id = request.headers.get("X-Razorpay-Event-Id", "")
        payload = request.data
        event_type = payload.get("event", "unknown")

        log = process_gateway_webhook(
            gateway="RAZORPAY",
            event_id=event_id,
            event_type=event_type,
            payload=payload,
        )
        return Response({"status": "received", "is_processed": log.is_processed}, status=status.HTTP_200_OK)


@method_decorator(csrf_exempt, name="dispatch")
class APIStripeWebhookView(APIView):
    """
    Asynchronous webhook handler for Stripe payment events.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=OpenApiTypes.OBJECT,
        responses={200: _WEBHOOK_RESPONSE_SCHEMA},
        summary="Stripe asynchronous webhook receiver",
        tags=["payments"],
    )
    def post(self, request):
        event_id = request.data.get("id", "")
        event_type = request.data.get("type", "unknown")
        payload = request.data

        log = process_gateway_webhook(
            gateway="STRIPE",
            event_id=event_id,
            event_type=event_type,
            payload=payload,
        )
        return Response({"status": "received", "is_processed": log.is_processed}, status=status.HTTP_200_OK)
