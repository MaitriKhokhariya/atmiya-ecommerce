from decimal import Decimal
from typing import Optional, List
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product, ProductImage, ProductVariant

@transaction.atomic
def create_product(
    *,
    vendor: Vendor,
    category: Category,
    name: str,
    sku: str,
    brand: str,
    description: str,
    base_price: Decimal,
    discount_price: Optional[Decimal] = None,
    tax_percentage: Decimal = Decimal("18.00"),
    is_active: bool = True,
    is_featured: bool = False,
    has_variants: bool = False,
    stock: int = 0,
    primary_image=None,
) -> Product:
    """
    Creates a new catalog product with transaction isolation.
    """
    if not vendor.is_live:
        raise ValidationError(_("Only approved and active vendors can create catalog products."))

    sku = sku.strip().upper()
    if Product.objects.filter(sku=sku).exists():
        raise ValidationError({"sku": _("A product with this SKU already exists.")})

    if discount_price and discount_price >= base_price:
        raise ValidationError({"discount_price": _("Discount price must be lower than base M.R.P. price.")})

    product = Product.objects.create(
        vendor=vendor,
        category=category,
        name=name.strip(),
        sku=sku,
        brand=brand.strip(),
        description=description.strip(),
        base_price=base_price,
        discount_price=discount_price,
        tax_percentage=tax_percentage,
        is_active=is_active,
        is_featured=is_featured,
        has_variants=has_variants,
        stock=stock if not has_variants else 0,
    )

    if primary_image:
        ProductImage.objects.create(
            product=product,
            image=primary_image,
            alt_text=product.name,
            is_primary=True,
        )

    return product


@transaction.atomic
def update_product(
    *,
    product: Product,
    category: Category,
    name: str,
    brand: str,
    description: str,
    base_price: Decimal,
    discount_price: Optional[Decimal] = None,
    tax_percentage: Decimal = Decimal("18.00"),
    is_active: bool = True,
    is_featured: bool = False,
    stock: int = 0,
) -> Product:
    """
    Updates an existing catalog product.
    """
    if discount_price and discount_price >= base_price:
        raise ValidationError({"discount_price": _("Discount price must be lower than base M.R.P. price.")})

    product.category = category
    product.name = name.strip()
    product.brand = brand.strip()
    product.description = description.strip()
    product.base_price = base_price
    product.discount_price = discount_price
    product.tax_percentage = tax_percentage
    product.is_active = is_active
    product.is_featured = is_featured
    if not product.has_variants:
        product.stock = stock

    product.save()
    return product


@transaction.atomic
def create_product_variant(
    *,
    product: Product,
    name: str,
    sku: str,
    price: Decimal,
    discount_price: Optional[Decimal] = None,
    stock: int = 0,
    color: str = "",
    size: str = "",
    weight_kg: Decimal = Decimal("0.000"),
    image=None,
    is_active: bool = True,
) -> ProductVariant:
    """
    Creates a variant for a multi-variant product.
    """
    sku = sku.strip().upper()
    if ProductVariant.objects.filter(sku=sku).exists():
        raise ValidationError({"sku": _("A product variant with this SKU already exists.")})

    variant = ProductVariant.objects.create(
        product=product,
        name=name.strip(),
        sku=sku,
        price=price,
        discount_price=discount_price,
        stock=stock,
        color=color.strip(),
        size=size.strip(),
        weight_kg=weight_kg,
        image=image,
        is_active=is_active,
    )

    if not product.has_variants:
        product.has_variants = True
        product.save(update_fields=["has_variants", "updated_at"])

    return variant


@transaction.atomic
def update_product_variant(
    *,
    variant: ProductVariant,
    name: str,
    price: Decimal,
    discount_price: Optional[Decimal] = None,
    stock: int = 0,
    color: str = "",
    size: str = "",
    weight_kg: Decimal = Decimal("0.000"),
    image=None,
    is_active: bool = True,
) -> ProductVariant:
    """
    Updates an existing variant.
    """
    variant.name = name.strip()
    variant.price = price
    variant.discount_price = discount_price
    variant.stock = stock
    variant.color = color.strip()
    variant.size = size.strip()
    variant.weight_kg = weight_kg
    if image is not None:
        variant.image = image
    variant.is_active = is_active
    variant.save()
    return variant


@transaction.atomic
def add_product_image(
    *,
    product: Product,
    image,
    alt_text: str = "",
    is_primary: bool = False,
) -> ProductImage:
    """
    Attaches a new image to a product's gallery.
    """
    return ProductImage.objects.create(
        product=product,
        image=image,
        alt_text=alt_text.strip() or product.name,
        is_primary=is_primary,
    )


@transaction.atomic
def delete_product(*, product: Product) -> None:
    """
    Safely deletes a product and associated images.
    """
    product.delete()
