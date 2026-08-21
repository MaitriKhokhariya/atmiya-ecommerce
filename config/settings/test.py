import os
import tempfile
from .base import *

DEBUG = False

# Ultra-fast password hasher for tests (10-20x faster)
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# In-memory SQLite database for test speed
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Fast in-memory cache for test isolation
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "atmiya-test-cache",
    }
}

# In-memory email backend
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Celery synchronous eager execution in tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = "memory://"
CELERY_RESULT_BACKEND = "cache+locmem://"

# Temporary test media directory
TEST_MEDIA_DIR = tempfile.mkdtemp(prefix="atmiya_test_media_")
MEDIA_ROOT = TEST_MEDIA_DIR

# Disable rate throttling in tests or set to high limits
REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = []
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
    "anon": "10000/minute",
    "user": "10000/minute",
    "auth": "10000/minute",
    "search": "10000/minute",
}
