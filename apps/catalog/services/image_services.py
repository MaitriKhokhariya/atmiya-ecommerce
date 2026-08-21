from typing import List
from django.core.files.uploadedfile import UploadedFile
from apps.catalog.models import Product, ProductImage
from apps.common.image_services import optimize_and_convert_to_webp

def save_optimized_product_image(
    *,
    product: Product,
    image_file: UploadedFile,
    alt_text: str = "",
    is_primary: bool = False,
    display_order: int = 0,
) -> ProductImage:
    """
    Optimizes an uploaded product image into WebP format and persists it into ProductImage gallery.
    """
    optimized_file = optimize_and_convert_to_webp(image_file, max_size=(1200, 1200), quality=85)
    
    # If this is the first image of the product, force is_primary=True
    if not product.images.exists():
        is_primary = True

    return ProductImage.objects.create(
        product=product,
        image=optimized_file,
        alt_text=alt_text or product.name,
        is_primary=is_primary,
        display_order=display_order,
    )


def bulk_upload_product_images(
    *,
    product: Product,
    images_list: List[UploadedFile],
) -> List[ProductImage]:
    """
    Processes and attaches multiple uploaded images to a product in sequential order.
    """
    created_images = []
    current_count = product.images.count()

    for idx, img_file in enumerate(images_list):
        is_primary = (current_count == 0 and idx == 0)
        order = current_count + idx
        img_obj = save_optimized_product_image(
            product=product,
            image_file=img_file,
            is_primary=is_primary,
            display_order=order,
        )
        created_images.append(img_obj)

    return created_images
