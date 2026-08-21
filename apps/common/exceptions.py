import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def atmiya_exception_handler(exc, context):
    """
    Custom DRF exception handler that wraps all error responses in a consistent
    Atmiya API envelope: { "error": "...", "detail": "...", "code": "..." }
    """
    response = exception_handler(exc, context)

    if response is not None:
        error_data = response.data

        # Flatten single-key detail errors
        if isinstance(error_data, dict) and "detail" in error_data and len(error_data) == 1:
            message = str(error_data["detail"])
        elif isinstance(error_data, list):
            message = "; ".join(str(e) for e in error_data)
        elif isinstance(error_data, dict):
            parts = []
            for field, errors in error_data.items():
                if isinstance(errors, list):
                    parts.append(f"{field}: {'; '.join(str(e) for e in errors)}")
                else:
                    parts.append(f"{field}: {errors}")
            message = " | ".join(parts)
        else:
            message = str(error_data)

        response.data = {
            "error": True,
            "status_code": response.status_code,
            "message": message,
        }

    else:
        # Unhandled server errors — log and return 500
        logger.exception(f"Unhandled exception in API view: {exc}")
        response = Response(
            {
                "error": True,
                "status_code": 500,
                "message": "An unexpected internal server error occurred. Please try again later.",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response
