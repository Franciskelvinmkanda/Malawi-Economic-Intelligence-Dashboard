from django.db import connection, OperationalError
from django.http import JsonResponse
from django.utils import timezone


def health(request):
    try:
        connection.ensure_connection()
    except OperationalError:
        return JsonResponse(
            {
                "status": "unhealthy",
                "service": "meid-api",
                "database": "unavailable",
                "timestamp": timezone.now().isoformat(),
            },
            status=503,
        )

    return JsonResponse(
        {
            "status": "ok",
            "service": "meid-api",
            "database": "connected",
            "timestamp": timezone.now().isoformat(),
        }
    )
