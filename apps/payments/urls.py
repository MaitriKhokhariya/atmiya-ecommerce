from django.urls import path
from apps.payments import views
from apps.payments import api_views

app_name = "payments"

urlpatterns = [
    # Web UI
    path("process/<str:order_number>/", views.PaymentProcessView.as_view(), name="payment_process"),

    # REST APIs
    path("api/payments/initiate/<str:order_number>/", api_views.APIInitiatePaymentView.as_view(), name="api_payment_initiate"),
    path("api/payments/verify/", api_views.APIVerifyPaymentView.as_view(), name="api_payment_verify"),

    # Webhooks
    path("webhook/razorpay/", api_views.APIRazorpayWebhookView.as_view(), name="webhook_razorpay"),
    path("webhook/stripe/", api_views.APIStripeWebhookView.as_view(), name="webhook_stripe"),
]
