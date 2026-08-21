from decimal import Decimal
from collections import defaultdict
from typing import Optional
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User, Address
from apps.cart.models import Cart
from apps.cart.services import clear_cart
from apps.inventory.services import reserve_stock, confirm_stock_sale, release_reserved_stock
from apps.inventory.models import Inventory
from apps.promotions.services import record_coupon_redemption
from apps.orders.models import Order, SubOrder, OrderItem, OrderStatusHistory

@transaction.atomic
def create_order_from_cart(
    *,
    user: User,
    cart: Cart,
    shipping_address: Address,
    payment_method: str = Order.PaymentMethod.COD,
    customer_notes: str = "",
) -> Order:
    """
    Creates an atomic multi-vendor order from the customer's shopping cart:
    1. Validates non-empty cart and inventory availability.
    2. Splitting: Groups cart items by vendor and creates child SubOrders.
    3. Locks and reserves inventory items using `reserve_stock()`.
    4. Calculates vendor commissions and net payouts.
    5. Records coupon redemption if applicable.
    6. Clears the cart upon successful creation.
    """
    cart_items = list(cart.items.select_related("product__vendor", "variant").all())
    if not cart_items:
        raise ValidationError(_("Your shopping cart is empty. Please add products before placing an order."))

    # 1. Group items by vendor
    vendor_items_map = defaultdict(list)
    for item in cart_items:
        vendor = item.product.vendor
        vendor_items_map[vendor].append(item)

    # 2. Financial Totals
    subtotal = cart.subtotal
    discount_total = cart.discount_total
    coupon_discount = cart.coupon_discount
    tax_total = cart.tax_total
    shipping_total = cart.shipping_total
    grand_total = cart.grand_total

    # 3. Create Parent Order
    order = Order.objects.create(
        user=user,
        status=Order.OrderStatus.CONFIRMED if payment_method == Order.PaymentMethod.COD else Order.OrderStatus.PENDING,
        payment_status=Order.PaymentStatus.PENDING,
        payment_method=payment_method,
        subtotal=subtotal,
        discount_total=discount_total,
        coupon_discount=coupon_discount,
        tax_total=tax_total,
        shipping_total=shipping_total,
        grand_total=grand_total,
        shipping_full_name=shipping_address.full_name,
        shipping_phone=shipping_address.phone_number,
        shipping_street_address=shipping_address.address_line_1,
        shipping_apartment=shipping_address.address_line_2 or "",
        shipping_city=shipping_address.city,
        shipping_state=shipping_address.state,
        shipping_postal_code=shipping_address.postal_code,
        shipping_country=shipping_address.country,
        applied_coupon_code=cart.coupon.code if cart.coupon else "",
        customer_notes=customer_notes,
    )

    # 4. Create Vendor Sub-Orders & Reserve Inventory
    sub_order_index = 1
    for vendor, items in vendor_items_map.items():
        v_subtotal = Decimal("0.00")
        v_discount = Decimal("0.00")
        v_tax = Decimal("0.00")
        v_items_total = Decimal("0.00")

        for item in items:
            base_p = item.variant.price if item.variant else item.product.base_price
            eff_p = item.unit_price
            v_subtotal += base_p * item.quantity
            v_discount += item.savings
            v_items_total += item.total_price
            v_tax += (item.total_price * (item.product.tax_percentage / Decimal("100.00"))).quantize(Decimal("0.01"))

        # Vendor commission economics
        comm_rate = vendor.commission_percentage
        comm_amount = (v_items_total * (comm_rate / Decimal("100.00"))).quantize(Decimal("0.01"))
        vendor_payout = v_items_total - comm_amount

        sub_order_number = f"{order.order_number}-V{sub_order_index:02d}"
        sub_order_index += 1

        sub_order = SubOrder.objects.create(
            order=order,
            vendor=vendor,
            sub_order_number=sub_order_number,
            status=SubOrder.SubOrderStatus.CONFIRMED if payment_method == Order.PaymentMethod.COD else SubOrder.SubOrderStatus.PENDING,
            subtotal=v_subtotal,
            discount_amount=v_discount,
            tax_amount=v_tax,
            shipping_amount=Decimal("0.00"),
            total_amount=v_items_total,
            commission_rate=comm_rate,
            commission_amount=comm_amount,
            vendor_payout=vendor_payout,
        )

        # Create Order Items and Lock Inventory
        for item in items:
            unit_price = item.unit_price
            total_price = item.total_price
            p_name = item.product.name
            v_name = item.variant.name if item.variant else ""
            sku = item.variant.sku if item.variant else item.product.sku

            OrderItem.objects.create(
                sub_order=sub_order,
                product=item.product,
                variant=item.variant,
                product_name=p_name,
                variant_name=v_name,
                sku=sku,
                unit_price=unit_price,
                quantity=item.quantity,
                tax_percentage=item.product.tax_percentage,
                total_price=total_price,
            )

            # Atomic inventory lock & reserve
            inv = Inventory.objects.select_for_update().filter(product=item.product, variant=item.variant).first()
            if inv:
                reserve_stock(inventory_id=inv.id, quantity=item.quantity, reference_id=sub_order.sub_order_number)

        # Initial Status History
        OrderStatusHistory.objects.create(
            sub_order=sub_order,
            status=sub_order.status,
            notes=f"Order created via {order.get_payment_method_display()}",
            changed_by=user,
        )

    # 5. Record Coupon Redemption
    if cart.coupon and coupon_discount > Decimal("0.00"):
        record_coupon_redemption(
            coupon=cart.coupon,
            user=user,
            order_reference=order.order_number,
            discount_amount=coupon_discount,
        )

    # 6. Clear shopping cart
    clear_cart(cart=cart)
    cart.coupon = None
    cart.save(update_fields=["coupon", "updated_at"])

    # 7. Update AI Product Co-Occurrence Graph
    try:
        from apps.recommendations.services import update_co_occurrences_from_order
        update_co_occurrences_from_order(order=order)
    except Exception:
        pass

    # 8. Asynchronously trigger Celery notification tasks upon transaction commit
    def _dispatch_async_tasks():
        try:
            from apps.orders.tasks import send_order_confirmation_email_task, send_vendor_order_notification_task
            send_order_confirmation_email_task.delay(order.id)
            for s_ord in order.sub_orders.all():
                send_vendor_order_notification_task.delay(s_ord.id)
        except Exception:
            pass

    transaction.on_commit(_dispatch_async_tasks)

    return order


@transaction.atomic
def update_suborder_status(
    *,
    sub_order_id: int,
    new_status: str,
    changed_by: Optional[User] = None,
    notes: str = "",
    tracking_number: str = "",
    courier_partner: str = "",
) -> SubOrder:
    """
    Updates the lifecycle status of a vendor sub-order and logs status audit history.
    """
    sub_order = SubOrder.objects.select_for_update().get(id=sub_order_id)
    old_status = sub_order.status
    sub_order.status = new_status

    if tracking_number:
        sub_order.tracking_number = tracking_number
    if courier_partner:
        sub_order.courier_partner = courier_partner

    if new_status == SubOrder.SubOrderStatus.SHIPPED and not sub_order.shipped_at:
        sub_order.shipped_at = timezone.now()
    elif new_status == SubOrder.SubOrderStatus.DELIVERED and not sub_order.delivered_at:
        sub_order.delivered_at = timezone.now()

    sub_order.save()

    OrderStatusHistory.objects.create(
        sub_order=sub_order,
        status=new_status,
        notes=notes or f"Status transitioned from {old_status} to {new_status}",
        changed_by=changed_by,
    )

    # Sync parent order status
    parent_order = sub_order.order
    sub_statuses = set(parent_order.sub_orders.values_list("status", flat=True))

    if all(s == SubOrder.SubOrderStatus.DELIVERED for s in sub_statuses):
        parent_order.status = Order.OrderStatus.DELIVERED
    elif all(s == SubOrder.SubOrderStatus.SHIPPED for s in sub_statuses):
        parent_order.status = Order.OrderStatus.SHIPPED
    elif any(s in [SubOrder.SubOrderStatus.SHIPPED, SubOrder.SubOrderStatus.DELIVERED] for s in sub_statuses):
        parent_order.status = Order.OrderStatus.PARTIALLY_SHIPPED
    elif all(s == SubOrder.SubOrderStatus.CANCELLED for s in sub_statuses):
        parent_order.status = Order.OrderStatus.CANCELLED
    else:
        parent_order.status = Order.OrderStatus.PROCESSING

    parent_order.save(update_fields=["status", "updated_at"])
    return sub_order


@transaction.atomic
def confirm_order_payment(
    *,
    order: Order,
    payment_reference: str = "",
) -> Order:
    """
    Called upon successful payment confirmation. Confirms inventory sales.
    """
    order.payment_status = Order.PaymentStatus.PAID
    order.status = Order.OrderStatus.CONFIRMED
    order.paid_at = timezone.now()
    order.save(update_fields=["payment_status", "status", "paid_at", "updated_at"])

    # Finalize stock sales across all sub-order items
    for sub in order.sub_orders.all():
        sub.status = SubOrder.SubOrderStatus.CONFIRMED
        sub.save(update_fields=["status", "updated_at"])

        for item in sub.items.all():
            inv = Inventory.objects.filter(product=item.product, variant=item.variant).first()
            if inv:
                confirm_stock_sale(inventory_id=inv.id, quantity=item.quantity, reference_id=sub.sub_order_number)

    return order


@transaction.atomic
def cancel_order(
    *,
    order: Order,
    cancelled_by: User,
    reason: str = "Customer requested cancellation",
) -> Order:
    """
    Cancels an order and releases all reserved inventory back to available stock.
    """
    if order.status in [Order.OrderStatus.SHIPPED, Order.OrderStatus.DELIVERED]:
        raise ValidationError(_("Shipped or delivered orders cannot be cancelled."))

    order.status = Order.OrderStatus.CANCELLED
    order.save(update_fields=["status", "updated_at"])

    for sub in order.sub_orders.all():
        sub.status = SubOrder.SubOrderStatus.CANCELLED
        sub.save(update_fields=["status", "updated_at"])

        for item in sub.items.all():
            inv = Inventory.objects.filter(product=item.product, variant=item.variant).first()
            if inv:
                release_reserved_stock(inventory_id=inv.id, quantity=item.quantity, reference_id=sub.sub_order_number)

        OrderStatusHistory.objects.create(
            sub_order=sub,
            status=SubOrder.SubOrderStatus.CANCELLED,
            notes=reason,
            changed_by=cancelled_by,
        )

    return order
