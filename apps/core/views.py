"""Vistas transversales del servicio."""
from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Healthcheck simple: confirma que la app y la base de datos responden."""

    permission_classes = [AllowAny]
    authentication_classes = []  # accesible sin token

    @extend_schema(summary="Healthcheck del servicio", tags=["infra"])
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            db_ok = True
        except Exception:
            db_ok = False

        payload = {"service": "essenz-auth", "status": "ok" if db_ok else "degraded", "database": db_ok}
        http_status = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response(payload, status=http_status)
