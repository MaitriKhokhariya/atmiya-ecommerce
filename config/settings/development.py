from .base import *

DEBUG = True

ALLOWED_HOSTS = ["*"]

# Database for local development (SQLite by default, or PostgreSQL if configured)
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# In local dev, if Redis is unavailable, fallback gracefully to LocMemCache
try:
    import redis
    r = redis.from_url(REDIS_URL, socket_connect_timeout=0.5)
    r.ping()
except Exception:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "unique-atmiya-local-cache",
        }
    }

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
