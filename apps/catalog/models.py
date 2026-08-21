from decimal import Decimal
from django.db import models
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimeStampedModel

class Category(TimeStampedModel):
    """
    Hierarchical product category model supporting nested parent-child trees.
    """
    name = models.CharField(max_length=100, unique=True, db_index=True)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        related_name="subcategories",
        blank=True,
        null=True,
        help_text=_("Parent category if this is a subcategory.")
    )
    description = models.TextField(blank=True)
    icon = models.CharField(
        max_length=50,
        blank=True,
        default="bi-tag",
        help_text=_("Bootstrap icon class name (e.g. bi-laptop, bi-phone).")
    )
    image = models.ImageField(upload_to="categories/%Y/%m/", blank=True, null=True)
    is_active = models.BooleanField(default=True, db_index=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")
        ordering = ["display_order", "name"]

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def is_root(self):
        return self.parent is None


class Product(TimeStampedModel):
    """
    Core product entity in the multi-vendor marketplace.
    """
    vendor = models.ForeignKey(
        "vendors.Vendor",
        on_delete=models.CASCADE,
        related_name="products",
        help_text=_("The vendor selling this item.")
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        help_text=_("The primary product category.")
    )
    name = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=280, unique=True, db_index=True)
    sku = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text=_("Stock Keeping Unit (Unique Identifier).")
    )
    brand = models.CharField(max_length=100, db_index=True)
    description = models.TextField(help_text=_("Comprehensive product description, specs, and details."))
    
    base_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text=_("M.R.P. / List price in INR.")
    )
    discount_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        help_text=_("Discounted selling price in INR (if on promotion).")
    )
    tax_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=18.00,
        help_text=_("GST/Tax rate applied to this product (e.g. 18.00%).")
    )
    
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text=_("Designates whether this product is listed for sale.")
    )
    is_featured = models.BooleanField(
        default=False,
        db_index=True,
        help_text=_("Showcase this product on the home marketplace banner.")
    )
    has_variants = models.BooleanField(
        default=False,
        help_text=_("Set to True if this product has size, color or spec variants.")
    )
    stock = models.PositiveIntegerField(
        default=0,
        help_text=_("Stock on hand (if product does not have variants).")
    )
    
    # Aggregated rating counters for instant performance without subqueries
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    total_reviews = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("Product")
        verbose_name_plural = _("Products")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_active", "is_featured"]),
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["vendor", "is_active"]),
            models.Index(fields=["brand", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.brand})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def effective_price(self) -> Decimal:
        """Returns discount_price if valid, otherwise base_price."""
        if self.discount_price and self.discount_price > 0 and self.discount_price < self.base_price:
            return self.discount_price
        return self.base_price

    @property
    def discount_percentage(self) -> int:
        """Calculates discount percentage off M.R.P."""
        if self.discount_price and self.discount_price < self.base_price:
            savings = self.base_price - self.discount_price
            return int((savings / self.base_price) * 100)
        return 0

    @property
    def is_in_stock(self) -> bool:
        if self.has_variants:
            return self.variants.filter(is_active=True, stock__gt=0).exists()
        return self.stock > 0

    @property
    def primary_image(self):
        primary = self.images.filter(is_primary=True).first()
        if primary:
            return primary
        return self.images.first()


class ProductImage(TimeStampedModel):
    """
    Stores gallery images for products.
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images"
    )
    image = models.ImageField(upload_to="products/%Y/%m/")
    alt_text = models.CharField(max_length=200, blank=True)
    is_primary = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("Product Image")
        verbose_name_plural = _("Product Images")
        ordering = ["display_order", "-is_primary", "-created_at"]

    def __str__(self):
        return f"Image for {self.product.name} ({'Primary' if self.is_primary else 'Gallery'})"

    def save(self, *args, **kwargs):
        if self.is_primary:
            ProductImage.objects.filter(
                product=self.product,
                is_primary=True
            ).exclude(pk=self.pk).update(is_primary=False)
        else:
            if not ProductImage.objects.filter(product=self.product).exclude(pk=self.pk).exists():
                self.is_primary = True
        super().save(*args, **kwargs)


class ProductVariant(TimeStampedModel):
    """
    Product variant entity (e.g. Size: Large, Color: Midnight, Storage: 256GB).
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants"
    )
    name = models.CharField(
        max_length=150,
        help_text=_("Variant label (e.g. '128GB / Space Gray' or 'XL / Navy Blue').")
    )
    sku = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text=_("Unique SKU for this variant.")
    )
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text=_("M.R.P. / List price for this variant.")
    )
    discount_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        help_text=_("Promotional selling price for this variant.")
    )
    stock = models.PositiveIntegerField(default=0)
    color = models.CharField(max_length=50, blank=True)
    size = models.CharField(max_length=50, blank=True)
    weight_kg = models.DecimalField(max_digits=6, decimal_places=3, default=0.000)
    image = models.ImageField(upload_to="variants/%Y/%m/", blank=True, null=True)
    is_active = models.BooleanField(default=True, db_index=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("Product Variant")
        verbose_name_plural = _("Product Variants")
        ordering = ["display_order", "name"]

    def __str__(self):
        return f"{self.product.name} - {self.name}"

    @property
    def effective_price(self) -> Decimal:
        if self.discount_price and self.discount_price > 0 and self.discount_price < self.price:
            return self.discount_price
        return self.price

    @property
    def discount_percentage(self) -> int:
        if self.discount_price and self.discount_price < self.price:
            savings = self.price - self.discount_price
            return int((savings / self.price) * 100)
        return 0
