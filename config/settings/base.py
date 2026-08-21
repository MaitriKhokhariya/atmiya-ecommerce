import os
from pathlib import Path
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "django-insecure-fallback-secret-key-replace-in-prod")

# Application definition
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "drf_spectacular",
    "crispy_forms",
    "crispy_bootstrap5",
]

LOCAL_APPS = [
    "apps.common",
    "apps.accounts",
    "apps.vendors",
    "apps.catalog",
    "apps.inventory",
    "apps.cart",
    "apps.wishlist",
    "apps.promotions",
    "apps.orders",
    "apps.payments",
    "apps.reviews",
    "apps.analytics",
    "apps.recommendations",
    "apps.search",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "apps.common.middleware.RequestIDMiddleware",
    "apps.common.middleware.RequestTimingMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.common.middleware.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.common.context_processors.site_settings",
                "apps.cart.context_processors.cart_context",
                "apps.wishlist.context_processors.wishlist_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Custom User Model
AUTH_USER_MODEL = "accounts.User"

# Authentication Backends (Email based authentication)
AUTHENTICATION_BACKENDS = [
    "apps.accounts.backends.EmailAuthBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Media files
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Crispy Forms Config
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Django REST Framework Settings
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.common.pagination.AtmiyaPageNumberPagination",
    "PAGE_SIZE": 12,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/minute",
        "user": "300/minute",
        "auth": "20/minute",     # for login/register endpoints
        "search": "120/minute",  # for search/autocomplete
    },
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "EXCEPTION_HANDLER": "apps.common.exceptions.atmiya_exception_handler",
}

# DRF Spectacular (OpenAPI 3.0 / Swagger) Settings
SPECTACULAR_SETTINGS = {
    "TITLE": "Atmiya Multi-Vendor E-Commerce API",
    "DESCRIPTION": (
        "## Atmiya Marketplace REST API\n\n"
        "Production-grade OpenAPI 3.0 documented REST APIs for the **Atmiya** Amazon-like "
        "multi-vendor e-commerce platform.\n\n"
        "### Authentication\n"
        "All protected endpoints require session-based authentication. "
        "Login via `POST /accounts/api/auth/login/` then use the session cookie.\n\n"
        "### Rate Limiting\n"
        "- Anonymous: **60 requests/minute**\n"
        "- Authenticated: **300 requests/minute**\n"
        "- Auth endpoints (login/register): **20 requests/minute**\n"
        "- Search/autocomplete: **120 requests/minute**"
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "CONTACT": {"name": "Atmiya Engineering", "email": "api@atmiya.com"},
    "LICENSE": {"name": "Proprietary"},
    "SCHEMA_PATH_PREFIX": r"/api/",
    "COMPONENT_SPLIT_REQUEST": True,
    "SORT_OPERATIONS": False,
    # Enum collision fixes — using direct Python list references
    "ENUM_NAME_OVERRIDES": {
        "UserRoleEnum": ["CUSTOMER", "VENDOR", "ADMIN"],
        "VendorApprovalEnum": ["PENDING", "APPROVED", "REJECTED", "SUSPENDED"],
        "VendorBusinessStatusEnum": ["ACTIVE", "INACTIVE", "VACATION", "SUSPENDED"],
        "OrderPaymentMethodEnum": ["COD", "RAZORPAY", "STRIPE", "WALLET"],
        "OrderStatusEnum": ["PENDING", "CONFIRMED", "PROCESSING", "PARTIALLY_SHIPPED", "SHIPPED", "DELIVERED", "CANCELLED", "RETURNED"],
        "SubOrderStatusEnum": ["PENDING", "CONFIRMED", "PROCESSING", "SHIPPED", "DELIVERED", "CANCELLED", "REFUNDED"],
        "PaymentStatusEnum": ["PENDING", "PROCESSING", "SUCCESS", "FAILED", "REFUNDED"],
        "CouponDiscountTypeEnum": ["PERCENTAGE", "FLAT"],
    },
    "ENUM_GENERATE_CHOICE_DESCRIPTION": True,
    "POSTPROCESSING_HOOKS": [
        "drf_spectacular.hooks.postprocess_schema_enums",
    ],
    "SWAGGER_UI_SETTINGS": {
        "deepLinking": True,
        "persistAuthorization": True,
        "displayOperationId": True,
        "filter": True,
    },
    "REDOC_UI_SETTINGS": {
        "hideDownloadButton": False,
        "expandResponses": "200,201",
    },
    "TAGS": [
        {"name": "auth", "description": "User registration, login, logout"},
        {"name": "users", "description": "User profile and address management"},
        {"name": "vendors", "description": "Vendor applications, stores, and analytics"},
        {"name": "catalog", "description": "Product listings, categories, and search"},
        {"name": "cart", "description": "Shopping cart management"},
        {"name": "wishlist", "description": "Wishlist items"},
        {"name": "promotions", "description": "Coupon codes and discount validation"},
        {"name": "orders", "description": "Order placement and tracking"},
        {"name": "payments", "description": "Payment initiation and webhook events"},
        {"name": "reviews", "description": "Customer product reviews and ratings"},
        {"name": "analytics", "description": "Platform and vendor analytics (admin/vendor only)"},
        {"name": "recommendations", "description": "AI-powered product recommendations"},
        {"name": "search", "description": "Full-text product search and autocomplete"},
        {"name": "inventory", "description": "Inventory and variant management"},
    ],
}

# Caching Configuration (Redis / Memory Cache)
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/1")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "atmiya-cache-cluster",
        "TIMEOUT": 300,  # 5 minutes default
        "OPTIONS": {
            "MAX_ENTRIES": 10000,
        },
        "KEY_PREFIX": "atmiya",
    }
}

# Cache TTL constants (in seconds)
CACHE_TTL_HOMEPAGE = 60 * 5  # 5 minutes
CACHE_TTL_CATEGORIES = 60 * 60  # 1 hour
CACHE_TTL_PRODUCT_DETAIL = 60 * 15  # 15 minutes
CACHE_TTL_VENDOR_STORE = 60 * 30  # 30 minutes

# Celery Background Task Queue Configuration
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://127.0.0.1:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://127.0.0.1:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 minutes max

# Celery Beat Scheduled Periodic Jobs
CELERY_BEAT_SCHEDULE = {
    "auto-cancel-unpaid-orders-every-15-mins": {
        "task": "apps.orders.tasks.auto_cancel_unpaid_orders_task",
        "schedule": 900.0,  # every 15 minutes
    },
    "cleanup-expired-carts-nightly": {
        "task": "apps.cart.tasks.cleanup_expired_guest_carts_task",
        "schedule": 86400.0,  # every 24 hours
    },
    "generate-vendor-payout-summaries-daily": {
        "task": "apps.analytics.tasks.generate_daily_vendor_payout_summaries_task",
        "schedule": 86400.0,  # every 24 hours
    },
}

# Login & Logout URLs
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:profile"
LOGOUT_REDIRECT_URL = "accounts:login"

# Email Configuration
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "Atmiya E-Commerce <noreply@atmiya.com>")

# Celery Configuration
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://127.0.0.1:6379/1")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://127.0.0.1:6379/2")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

# Redis Cache Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}
