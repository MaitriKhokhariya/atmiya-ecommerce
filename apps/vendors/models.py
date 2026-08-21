from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimeStampedModel

class Vendor(TimeStampedModel):
    """
    Vendor model representing a multi-vendor storefront on the Atmiya platform.
    Directly associated with a User account with role=VENDOR.
    """
    class BusinessStatus(models.TextChoices):
        ACTIVE = "ACTIVE", _("Active")
        INACTIVE = "INACTIVE", _("Inactive (Temporarily Closed)")
        SUSPENDED = "SUSPENDED", _("Suspended")

    class ApprovalStatus(models.TextChoices):
        PENDING = "PENDING", _("Pending Verification")
        APPROVED = "APPROVED", _("Approved (Live)")
        REJECTED = "REJECTED", _("Application Rejected")

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vendor_profile",
        help_text=_("The user account owning this vendor storefront.")
    )
    store_name = models.CharField(
        max_length=150,
        unique=True,
        db_index=True,
        help_text=_("The public storefront display name.")
    )
    slug = models.SlugField(
        max_length=180,
        unique=True,
        db_index=True,
        help_text=_("Unique URL slug for the vendor's storefront.")
    )
    description = models.TextField(
        blank=True,
        help_text=_("A detailed summary of the store, its mission, and its offerings.")
    )
    logo = models.ImageField(
        upload_to="vendors/logos/%Y/%m/",
        blank=True,
        null=True,
        help_text=_("Store square logo or branding icon.")
    )
    banner = models.ImageField(
        upload_to="vendors/banners/%Y/%m/",
        blank=True,
        null=True,
        help_text=_("Wide banner image displayed on the storefront header.")
    )
    support_email = models.EmailField(
        help_text=_("Customer service and order enquiry email address.")
    )
    support_phone = models.CharField(
        max_length=20,
        blank=True,
        help_text=_("Customer care phone number.")
    )
    business_address = models.TextField(
        help_text=_("Physical registered business address.")
    )
    tax_number = models.CharField(
        max_length=50,
        blank=True,
        help_text=_("GST / Tax Identification number (GSTIN).")
    )
    business_status = models.CharField(
        max_length=20,
        choices=BusinessStatus.choices,
        default=BusinessStatus.ACTIVE,
        db_index=True
    )
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        db_index=True,
        help_text=_("Platform administrator approval status.")
    )
    commission_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=10.00,
        help_text=_("Platform commission fee percentage on sales (e.g. 10.00%).")
    )
    rejection_reason = models.TextField(
        blank=True,
        help_text=_("Reason provided by administrators if application is rejected.")
    )
    approved_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text=_("Timestamp when vendor was formally approved by platform admin.")
    )

    class Meta:
        verbose_name = _("Vendor")
        verbose_name_plural = _("Vendors")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["approval_status", "business_status"]),
            models.Index(fields=["slug"]),
        ]

    def __str__(self):
        return f"{self.store_name} ({self.get_approval_status_display()})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.store_name)
            slug = base_slug
            counter = 1
            while Vendor.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def is_live(self):
        """True if the vendor is approved and active for selling."""
        return (
            self.approval_status == self.ApprovalStatus.APPROVED and
            self.business_status == self.BusinessStatus.ACTIVE
        )
