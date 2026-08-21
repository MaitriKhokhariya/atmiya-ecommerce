import time
import uuid
import logging
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings

logger = logging.getLogger("apps.performance")


class RequestIDMiddleware(MiddlewareMixin):
    """
    Injects a unique Request-ID into every incoming request and attaches it
    to response headers and logging contexts for distributed tracing.
    """
    def process_request(self, request):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.id = request_id

    def process_response(self, request, response):
        if hasattr(request, "id"):
            response["X-Request-ID"] = request.id
        return response


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Injects production-grade HTTP security headers on all responses.
    """
    def process_response(self, request, response):
        response["X-Content-Type-Options"] = "nosniff"
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response["X-XSS-Protection"] = "1; mode=block"
        return response


class RequestTimingMiddleware(MiddlewareMixin):
    """
    Tracks request execution duration and logs slow queries/views for profiling.
    """
    def process_request(self, request):
        request._start_time = time.time()

    def process_response(self, request, response):
        if hasattr(request, "_start_time"):
            duration_ms = round((time.time() - request._start_time) * 1000, 2)
            response["X-Response-Time"] = f"{duration_ms}ms"
            
            # Log slow requests exceeding threshold (> 1000ms)
            if duration_ms > 1000:
                logger.warning(
                    f"Slow Request Detected: {request.method} {request.path} took {duration_ms}ms "
                    f"[Status: {response.status_code}, User: {getattr(request, 'user', 'Anonymous')}]"
                )
        return response
