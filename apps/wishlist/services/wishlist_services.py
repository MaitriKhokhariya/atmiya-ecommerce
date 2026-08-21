from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User
from apps.catalog.models import Product
from apps.wishlist.models import Wishlist, WishlistItem
from apps.cart.services import get_or_create_cart, add_item_to_cart

@transaction.atomic
def get_or_create_wishlist(*, user: User) -> Wishlist:
    """
    Retrieves or creates the user's wishlist container.
    """
    wishlist, _ = Wishlist.objects.get_or_create(user=user)
    return wishlist


@transaction.atomic
def add_to_wishlist(*, user: User, product: Product) -> WishlistItem:
    """
    Adds a product to the user's wishlist, preventing duplicate entries.
    """
    wishlist = get_or_create_wishlist(user=user)
    item, created = WishlistItem.objects.get_or_create(wishlist=wishlist, product=product)
    return item


@transaction.atomic
def remove_from_wishlist(*, user: User, product_id: int) -> None:
    """
    Removes a product from the user's wishlist.
    """
    wishlist = get_or_create_wishlist(user=user)
    WishlistItem.objects.filter(wishlist=wishlist, product_id=product_id).delete()


@transaction.atomic
def move_wishlist_item_to_cart(*, user: User, product_id: int) -> None:
    """
    Moves an item from wishlist into the active shopping cart and removes it from wishlist.
    """
    wishlist = get_or_create_wishlist(user=user)
    try:
        wishlist_item = WishlistItem.objects.select_related("product").get(wishlist=wishlist, product_id=product_id)
    except WishlistItem.DoesNotExist:
        raise ValidationError(_("Item not found in wishlist."))

    cart = get_or_create_cart(user=user)
    add_item_to_cart(cart=cart, product=wishlist_item.product, quantity=1)
    wishlist_item.delete()


@transaction.atomic
def clear_wishlist(*, user: User) -> None:
    """
    Removes all items from the user's wishlist.
    """
    wishlist = get_or_create_wishlist(user=user)
    wishlist.items.all().delete()
