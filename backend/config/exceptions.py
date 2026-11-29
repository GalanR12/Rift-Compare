from typing import Any

from rest_framework.response import Response
from rest_framework.views import exception_handler


def safe_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        if isinstance(detail, dict) and "detail" in detail:
            message = str(detail["detail"])
        else:
            message = "The request could not be completed."
            if isinstance(detail, dict):
                for value in detail.values():
                    if isinstance(value, list) and value:
                        message = str(value[0])
                        break
                    if isinstance(value, str):
                        message = value
                        break
        response.data = {
            "error": {
                "message": message,
                "code": getattr(exc, "default_code", "request_error"),
            }
        }
    return response
