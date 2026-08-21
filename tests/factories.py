"""
Centralized Test Factories for Atmiya E-Commerce Platform.
Provides easy creation of consistent test entities across E2E and integration tests.
"""
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.vendors.models import Vendor
from apps.catalog.models import Category, Product, ProductVariant
from apps.accounts.models import Address
from apps.promotions.models import Coupon
from apps.cart.services import get_or_create_cart, add_item_to_cart
from apps.orders.models import Order, SubOrder, OrderItem
from apps.reviews.models import Review

User = get_user_model()


def create_test_customer(email="customer@atmiya.com", password="Password123!", **kwargs):
    defaults = {
        "first_name": "Test",
        "last_name": "Customer",
        "role": User.Role.CUSTOMER,
        "is_verified": True,
    }
    defaults.update(kwargs)
    return User.objects.create_user(email=email, password=password, **defaults)


def create_test_vendor_user(email="seller@atmiya.com", password="Password123!", **kwargs):
    defaults = {
        "first_name": "Test",
        "last_name": "Vendor",
        "role": User.Role.VENDOR,
        "is_verified": True,
    }
    defaults.update(kwargs)
    return User.objects.create_user(email=email, password=password, **defaults)


def create_test_admin(email="admin@atmiya.com", password="Password123!", **kwargs):
    defaults = {
        "first_name": "Super",
        "last_name": "Admin",
        "role": User.Role.ADMIN,
        "is_staff": True,
        "is_superuser": True,
    }
    defaults.update(kwargs)
    return User.objects.create_user(email=email, password=password, **defaults)


def create_test_vendor(user=None, store_name="Atmiya Electronics", approval_status=Vendor.ApprovalStatus.APPROVED, **kwargs):
    if not user:
        user = create_test_vendor_user(email=f"vendor_{timezone.now().timestamp()}@atmiya.com")
    defaults = {
        "store_name": store_name,
        "description": "Authorized vendor storefront on Atmiya",
        "support_email": "support@store.com",
        "support_phone": "+919876543210",
        "business_address": "123 Tech Park, Bangalore",
        "commission_percentage": Decimal("10.00"),
        "approval_status": approval_status,
        "business_status": Vendor.BusinessStatus.ACTIVE,
    }
    if "commission_rate" in kwargs:
        kwargs["commission_percentage"] = kwargs.pop("commission_rate")
    defaults.update(kwargs)
    return Vendor.objects.create(user=user, **defaults)


def create_test_category(name="Electronics", slug="electronics", parent=None, **kwargs):
    defaults = {
        "name": name,
        "slug": slug,
        "parent": parent,
        "description": f"{name} department category",
    }
    defaults.update(kwargs)
    return Category.objects.create(**defaults)


def create_test_product(vendor, category, name="Smartphone Pro", sku="SPRO-001", base_price="19999.00", stock=50, **kwargs):
    defaults = {
        "name": name,
        "sku": sku,
        "brand": "Atmiya Brand",
        "base_price": Decimal(str(base_price)),
        "stock": stock,
        "is_active": True,
        "description": "High performance test product",
    }
    defaults.update(kwargs)
    product = Product.objects.create(vendor=vendor, category=category, **defaults)
    from apps.inventory.models import Inventory
    Inventory.objects.get_or_create(
        product=product,
        variant=None,
        defaults={
            "vendor": vendor,
            "sku": sku,
            "quantity_available": stock,
        }
    )
    return product


def create_test_variant(product, name="128GB Black", sku="SPRO-001-BLK", price="19999.00", stock=25, **kwargs):
    defaults = {
        "name": name,
        "sku": sku,
        "price": Decimal(str(price)),
        "stock": stock,
        "color": "Black",
        "size": "128GB",
        "is_active": True,
    }
    defaults.update(kwargs)
    variant = ProductVariant.objects.create(product=product, **defaults)
    from apps.inventory.models import Inventory
    Inventory.objects.get_or_create(
        product=product,
        variant=variant,
        defaults={
            "vendor": product.vendor,
            "sku": sku,
            "quantity_available": stock,
        }
    )
    return variant


def create_test_address(user, full_name="Test Customer", is_default=True, **kwargs):
    defaults = {
        "full_name": full_name,
        "phone_number": "9876543210",
        "address_line_1": "Flat 101, Galaxy Heights",
        "city": "Mumbai",
        "state": "Maharashtra",
        "postal_code": "400001",
        "country": "India",
        "is_default": is_default,
    }
    defaults.update(kwargs)
    return Address.objects.create(user=user, **defaults)


def create_test_coupon(code="SAVE10", discount_type=Coupon.DiscountType.PERCENTAGE, discount_value=10, **kwargs):
    now = timezone.now()
    defaults = {
        "code": code.upper(),
        "title": f"Special Offer {code.upper()}",
        "discount_type": discount_type,
        "discount_value": Decimal(str(discount_value)),
        "min_purchase_amount": Decimal("500.00"),
        "usage_limit_total": 100,
        "is_active": True,
        "valid_from": now - timezone.timedelta(days=1),
        "valid_to": now + timezone.timedelta(days=30),
    }
    if "minimum_order_amount" in kwargs:
        kwargs["min_purchase_amount"] = kwargs.pop("minimum_order_amount")
    if "usage_limit" in kwargs:
        kwargs["usage_limit_total"] = kwargs.pop("usage_limit")
    defaults.update(kwargs)
    return Coupon.objects.create(**defaults)
