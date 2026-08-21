import functools
from typing import Callable, Any, Optional, List
from django.core.cache import cache
from django.conf import settings
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

# Cache Key Namespace Generators
def cache_key_homepage() -> str:
    return "atmiya:catalog:home:featured_and_deals"

def cache_key_categories_tree() -> str:
    return "atmiya:catalog:categories:root_tree"

def cache_key_product_detail(slug: str) -> str:
    return f"atmiya:catalog:product:{slug.strip().lower()}"

def cache_key_vendor_store(slug: str) -> str:
    return f"atmiya:vendors:store:{slug.strip().lower()}"

def cache_key_approved_vendors() -> str:
    return "atmiya:vendors:approved_list"


def get_or_set_cache(key: str, callable_fn: Callable[[], Any], timeout: int = 300) -> Any:
    """
    Retrieves data from cache or evaluates callable_fn, caches the result, and returns it.
    """
    val = cache.get(key)
    if val is not None:
        return val

    result = callable_fn()
    if result is not None:
        cache.set(key, result, timeout=timeout)
    return result


def invalidate_cache_keys(*keys: str) -> None:
    """
    Deletes specific cache keys immediately.
    """
    for key in keys:
        cache.delete(key)


# Smart Invalidation Signals

def connect_cache_invalidation_signals():
    """
    Binds post_save and post_delete signals on models to invalidate affected cache keys.
    """
    from apps.catalog.models import Product, Category
    from apps.vendors.models import Vendor
    from apps.reviews.models import Review

    @receiver([post_save, post_delete], sender=Product, weak=False)
    def invalidate_product_cache(sender, instance, **kwargs):
        keys = [
            cache_key_homepage(),
            cache_key_product_detail(instance.slug),
        ]
        invalidate_cache_keys(*keys)

    @receiver([post_save, post_delete], sender=Category, weak=False)
    def invalidate_category_cache(sender, instance, **kwargs):
        keys = [
            cache_key_homepage(),
            cache_key_categories_tree(),
        ]
        invalidate_cache_keys(*keys)

    @receiver([post_save, post_delete], sender=Vendor, weak=False)
    def invalidate_vendor_cache(sender, instance, **kwargs):
        keys = [
            cache_key_homepage(),
            cache_key_approved_vendors(),
            cache_key_vendor_store(instance.slug),
        ]
        invalidate_cache_keys(*keys)

    @receiver([post_save, post_delete], sender=Review, weak=False)
    def invalidate_review_product_cache(sender, instance, **kwargs):
        if instance.product:
            invalidate_cache_keys(cache_key_product_detail(instance.product.slug))
