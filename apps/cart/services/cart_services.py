from typing import Optional
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.catalog.models import Product, ProductVariant
from apps.cart.models import Cart, CartItem

@transaction.atomic
def get_or_create_cart(
    *,
    user: Optional[User] = None,
    session_key: Optional[str] = None,
) -> Cart:
    """
    Retrieves or creates a shopping cart for a logged-in user or guest session.
    """
    if user and user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=user, defaults={"session_key": session_key})
        return cart

    if session_key:
        cart, _ = Cart.objects.get_or_create(user=None, session_key=session_key)
        return cart

    raise ValidationError(_("Either an authenticated user or a valid session key is required to obtain a cart."))


@transaction.atomic
def add_item_to_cart(
    *,
    cart: Cart,
    product: Product,
    variant: Optional[ProductVariant] = None,
    quantity: int = 1,
) -> CartItem:
    """
    Adds a product or variant to the shopping cart, incrementing quantity if already present.
    """
    if quantity <= 0:
        raise ValidationError(_("Quantity must be at least 1."))

    if variant and variant.product != product:
        raise ValidationError(_("Selected variant does not belong to this product."))

    # Verify active status
    if not product.is_active or not product.vendor.is_live:
        raise ValidationError(_("This product is currently unavailable for purchase."))

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        variant=variant,
        defaults={"quantity": quantity}
    )

    if not created:
        cart_item.quantity += quantity
        cart_item.save(update_fields=["quantity", "updated_at"])

    return cart_item


@transaction.atomic
def update_cart_item_quantity(
    *,
    cart: Cart,
    item_id: int,
    quantity: int,
) -> Optional[CartItem]:
    """
    Updates the quantity of a specific cart item. Removes item if quantity <= 0.
    """
    try:
        cart_item = CartItem.objects.get(id=item_id, cart=cart)
    except CartItem.DoesNotExist:
        raise ValidationError(_("Cart item not found."))

    if quantity <= 0:
        cart_item.delete()
        return None

    cart_item.quantity = quantity
    cart_item.save(update_fields=["quantity", "updated_at"])
    return cart_item


@transaction.atomic
def remove_item_from_cart(
    *,
    cart: Cart,
    item_id: int,
) -> None:
    """
    Removes an item from the cart.
    """
    CartItem.objects.filter(id=item_id, cart=cart).delete()


@transaction.atomic
def clear_cart(*, cart: Cart) -> None:
    """
    Empties all items from the cart.
    """
    cart.items.all().delete()


@transaction.atomic
def merge_session_cart_to_user(
    *,
    user: User,
    session_key: str,
) -> Cart:
    """
    Merges an anonymous guest session cart into the authenticated user's cart on login.
    """
    if not session_key:
        return get_or_create_cart(user=user)

    user_cart = get_or_create_cart(user=user)
    guest_cart = Cart.objects.filter(user=None, session_key=session_key).first()

    if not guest_cart or guest_cart == user_cart:
        return user_cart

    # Transfer items
    for guest_item in guest_cart.items.all():
        existing_item = user_cart.items.filter(
            product=guest_item.product,
            variant=guest_item.variant
        ).first()

        if existing_item:
            existing_item.quantity += guest_item.quantity
            existing_item.save(update_fields=["quantity", "updated_at"])
        else:
            guest_item.cart = user_cart
            guest_item.save(update_fields=["cart", "updated_at"])

    guest_cart.delete()
    return user_cart
