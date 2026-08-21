import logging
from typing import Optional
from itertools import combinations
from django.db.models import F
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Product
from apps.orders.models import Order
from apps.recommendations.models import ProductViewLog, ProductCoOccurrence

logger = logging.getLogger(__name__)

def record_product_view(
    *,
    product: Product,
    user: Optional[User] = None,
    session_key: Optional[str] = None,
) -> Optional[ProductViewLog]:
    """
    Records a browsing impression for recommendation intelligence.
    """
    if not user and not session_key:
        return None

    # De-duplicate excessive logging within the same 5-minute window
    recent = ProductViewLog.objects.filter(
        product=product,
        user=user if user and user.is_authenticated else None,
        session_key=session_key if (not user or not user.is_authenticated) else "",
        viewed_at__gte=timezone.now() - timezone.timedelta(minutes=5)
    ).first()

    if recent:
        return recent

    return ProductViewLog.objects.create(
        product=product,
        user=user if user and user.is_authenticated else None,
        session_key=session_key if (not user or not user.is_authenticated) else "",
    )


def update_co_occurrences_from_order(order: Order) -> int:
    """
    Analyzes all product pairs ordered together in an Order and updates the co-occurrence matrix.
    """
    from apps.orders.models import OrderItem
    product_ids = list(OrderItem.objects.filter(sub_order__order=order).values_list("product_id", flat=True).distinct())
    if len(product_ids) < 2:
        return 0

    updated_pairs_count = 0
    # Generate undirected pairs (p1, p2) and store both directions for bidirectional lookup
    for p_id_a, p_id_b in combinations(product_ids, 2):
        if p_id_a == p_id_b:
            continue

        # Forward pair (A -> B)
        obj_ab, created_ab = ProductCoOccurrence.objects.get_or_create(
            product_a_id=p_id_a,
            product_b_id=p_id_b,
            defaults={"score": 1}
        )
        if not created_ab:
            ProductCoOccurrence.objects.filter(id=obj_ab.id).update(score=F("score") + 1)

        # Reverse pair (B -> A)
        obj_ba, created_ba = ProductCoOccurrence.objects.get_or_create(
            product_a_id=p_id_b,
            product_b_id=p_id_a,
            defaults={"score": 1}
        )
        if not created_ba:
            ProductCoOccurrence.objects.filter(id=obj_ba.id).update(score=F("score") + 1)

        updated_pairs_count += 1

    return updated_pairs_count
