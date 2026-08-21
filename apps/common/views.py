import os
import time
import shutil
from django.db import connection
from django.core.cache import cache
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render
from django.views.generic import View
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers

class HealthCheckView(View):
    """
    Comprehensive system health diagnostic endpoint.
    Verifies database connectivity, Redis cache cluster, and disk storage.
    """
    def get(self, request, *args, **kwargs):
        health_status = {
            "status": "healthy",
            "timestamp": time.time(),
            "environment": os.getenv("DJANGO_SETTINGS_MODULE", "development"),
            "components": {}
        }
        status_code = 200

        # 1. Check Database
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()
            health_status["components"]["database"] = {"status": "up", "engine": connection.vendor}
        except Exception as e:
            health_status["status"] = "degraded"
            health_status["components"]["database"] = {"status": "down", "error": str(e)}
            status_code = 503

        # 2. Check Redis / Cache
        try:
            cache_key = "_health_ping_test"
            cache.set(cache_key, "pong", timeout=10)
            val = cache.get(cache_key)
            if val == "pong":
                health_status["components"]["cache"] = {"status": "up"}
            else:
                health_status["status"] = "degraded"
                health_status["components"]["cache"] = {"status": "down", "error": "Value mismatch"}
                status_code = 503
        except Exception as e:
            health_status["status"] = "degraded"
            health_status["components"]["cache"] = {"status": "down", "error": str(e)}
            status_code = 503

        # 3. Check Disk Storage
        try:
            total, used, free = shutil.disk_usage("/")
            free_gb = round(free / (1024 ** 3), 2)
            total_gb = round(total / (1024 ** 3), 2)
            health_status["components"]["disk"] = {
                "status": "up",
                "free_gb": free_gb,
                "total_gb": total_gb,
            }
        except Exception:
            health_status["components"]["disk"] = {"status": "unknown"}

        return JsonResponse(health_status, status=status_code)


# ==========================================
# Custom Error Handlers
# ==========================================

def custom_bad_request(request, exception=None):
    if request.path.startswith("/api/"):
        return JsonResponse({"error": "Bad Request", "detail": str(exception) if exception else "Malformed request"}, status=400)
    return render(request, "errors/400.html", status=400)


def custom_permission_denied(request, exception=None):
    if request.path.startswith("/api/"):
        return JsonResponse({"error": "Forbidden", "detail": "You do not have permission to access this resource."}, status=403)
    return render(request, "errors/403.html", status=403)


def custom_page_not_found(request, exception=None):
    if request.path.startswith("/api/"):
        return JsonResponse({"error": "Not Found", "detail": "The requested API endpoint does not exist."}, status=404)
    return render(request, "errors/404.html", status=404)


def custom_server_error(request):
    if request.path.startswith("/api/"):
        return JsonResponse({"error": "Internal Server Error", "detail": "An unexpected error occurred on the server."}, status=500)
    return render(request, "errors/500.html", status=500)
