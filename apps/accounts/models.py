from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.common.models import TimeStampedModel

class UserManager(BaseUserManager):
    """
    Custom user manager where email is the unique identifier
    for authentication instead of usernames.
    """
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_("The Email field must be set"))
        email = self.normalize_email(email)
        extra_fields.setdefault("username", email.split("@")[0])
        extra_fields.setdefault("role", User.Role.CUSTOMER)
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", User.Role.ADMIN)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    Custom User model supporting multi-vendor roles and email-first authentication.
    """
    class Role(models.TextChoices):
        CUSTOMER = "CUSTOMER", _("Customer")
        VENDOR = "VENDOR", _("Vendor")
        ADMIN = "ADMIN", _("Administrator")

    # Email is unique and primary identifier
    email = models.EmailField(_("email address"), unique=True, db_index=True)
    username = models.CharField(_("username"), max_length=150, blank=True, null=True)
    
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
        db_index=True,
        help_text=_("Designates the user's role on the platform.")
    )
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    is_verified = models.BooleanField(
        default=False,
        help_text=_("Designates whether this user has verified their email address.")
    )
    avatar = models.ImageField(upload_to="avatars/%Y/%m/", blank=True, null=True)
    
    # Track login timestamps
    last_login_ip = models.GenericIPAddressField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        verbose_name = _("User")
        verbose_name_plural = _("Users")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email", "role"]),
        ]

    def __str__(self):
        return f"{self.email} ({self.get_role_display()})"

    @property
    def full_name(self):
        name = f"{self.first_name} {self.last_name}".strip()
        return name if name else self.email.split("@")[0]

    @property
    def is_vendor(self):
        return self.role == self.Role.VENDOR

    @property
    def is_customer(self):
        return self.role == self.Role.CUSTOMER

    @property
    def is_platform_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser


class Address(TimeStampedModel):
    """
    Stores customer delivery and billing addresses.
    Supports multiple addresses per user and designated defaults.
    """
    class AddressType(models.TextChoices):
        SHIPPING = "SHIPPING", _("Shipping Address")
        BILLING = "BILLING", _("Billing Address")

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="addresses",
        help_text=_("The user who owns this address.")
    )
    full_name = models.CharField(max_length=100, help_text=_("Contact person full name"))
    phone_number = models.CharField(max_length=20, help_text=_("Contact phone number"))
    address_line_1 = models.CharField(max_length=255, help_text=_("Street address, P.O. box, company name"))
    address_line_2 = models.CharField(max_length=255, blank=True, help_text=_("Apartment, suite, unit, building, floor"))
    landmark = models.CharField(max_length=150, blank=True, help_text=_("Nearby landmark (e.g. Near City Mall)"))
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100, default="India")
    address_type = models.CharField(
        max_length=20,
        choices=AddressType.choices,
        default=AddressType.SHIPPING
    )
    is_default = models.BooleanField(
        default=False,
        help_text=_("Set as default address for this address type.")
    )

    class Meta:
        verbose_name = _("Address")
        verbose_name_plural = _("Addresses")
        ordering = ["-is_default", "-created_at"]
        indexes = [
            models.Index(fields=["user", "address_type", "is_default"]),
        ]

    def __str__(self):
        return f"{self.full_name} - {self.city}, {self.postal_code} ({self.get_address_type_display()})"

    def save(self, *args, **kwargs):
        # If this address is set as default, unset any other default for this user and address type
        if self.is_default:
            Address.objects.filter(
                user=self.user,
                address_type=self.address_type,
                is_default=True
            ).exclude(pk=self.pk).update(is_default=False)
        else:
            # If this is the user's only address for this type, automatically make it default
            if not Address.objects.filter(user=self.user, address_type=self.address_type).exclude(pk=self.pk).exists():
                self.is_default = True

        super().save(*args, **kwargs)
