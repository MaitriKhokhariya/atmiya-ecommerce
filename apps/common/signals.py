import os
import logging
from django.db.models.signals import post_delete
from django.dispatch import receiver

logger = logging.getLogger(__name__)

def connect_file_cleanup_signals():
    """
    Connects post_delete signals on models with ImageField/FileField to delete physical files from storage.
    """
    from apps.catalog.models import ProductImage
    from apps.vendors.models import Vendor
    from apps.reviews.models import ReviewImage

    @receiver(post_delete, sender=ProductImage, weak=False)
    def delete_product_image_file(sender, instance, **kwargs):
        if instance.image and hasattr(instance.image, "path"):
            try:
                if os.path.isfile(instance.image.path):
                    os.remove(instance.image.path)
                    logger.info(f"Deleted physical image file: {instance.image.path}")
            except Exception as e:
                logger.error(f"Error removing image file {instance.image.path}: {e}")

    @receiver(post_delete, sender=ReviewImage, weak=False)
    def delete_review_image_file(sender, instance, **kwargs):
        if instance.image and hasattr(instance.image, "path"):
            try:
                if os.path.isfile(instance.image.path):
                    os.remove(instance.image.path)
            except Exception as e:
                logger.error(f"Error removing review image {instance.image.path}: {e}")
