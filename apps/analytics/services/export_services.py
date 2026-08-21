import csv
import io
from typing import Optional
from django.http import HttpResponse
from apps.orders.models import Order, SubOrder
from apps.vendors.models import Vendor

def generate_orders_csv_report() -> HttpResponse:
    """
    Generates a CSV export of all platform orders with financial summaries.
    """
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="atmiya_orders_report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "Order Number",
        "Customer Name",
        "Customer Email",
        "Order Date",
        "Subtotal (INR)",
        "Discount (INR)",
        "Coupon Discount (INR)",
        "Tax (INR)",
        "Grand Total (INR)",
        "Payment Method",
        "Payment Status",
        "Order Status",
        "Shipping City",
        "Shipping State",
    ])

    orders = Order.objects.select_related("user").order_by("-created_at")
    for o in orders:
        writer.writerow([
            o.order_number,
            o.shipping_full_name,
            o.user.email if o.user else "Guest",
            o.created_at.strftime("%Y-%m-%d %H:%M"),
            o.subtotal,
            o.discount_total,
            o.coupon_discount,
            o.tax_total,
            o.grand_total,
            o.payment_method,
            o.payment_status,
            o.status,
            o.shipping_city,
            o.shipping_state,
        ])

    return response


def generate_vendor_payouts_csv_report() -> HttpResponse:
    """
    Generates a CSV export of all vendor sub-orders with commission and net payout breakdowns.
    """
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="atmiya_vendor_payouts_report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "Sub-Order Number",
        "Parent Order #",
        "Vendor Store Name",
        "Order Date",
        "Order Total (INR)",
        "Commission Rate (%)",
        "Platform Commission (INR)",
        "Net Vendor Payout (INR)",
        "Status",
        "Courier Partner",
        "Tracking Number",
    ])

    sub_orders = SubOrder.objects.select_related("order", "vendor").order_by("-created_at")
    for s in sub_orders:
        writer.writerow([
            s.sub_order_number,
            s.order.order_number,
            s.vendor.store_name,
            s.created_at.strftime("%Y-%m-%d %H:%M"),
            s.total_amount,
            s.commission_rate,
            s.commission_amount,
            s.vendor_payout,
            s.status,
            s.courier_partner,
            s.tracking_number,
        ])

    return response
