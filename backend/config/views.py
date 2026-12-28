"""Endpoints shared by our deployment probes and local development."""

from django.db import connection
from django.db.utils import DatabaseError
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_GET


@require_GET
def api_index(_request):
    return JsonResponse(
        {
            "service": "Drive Weather API",
            "health": reverse("health"),
            "documentation": reverse("api-docs"),
        }
    )


@require_GET
def health_check(_request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return JsonResponse(
            {"status": "unavailable", "database": "unavailable"}, status=503
        )
    return JsonResponse({"status": "ok", "database": "ok"})
