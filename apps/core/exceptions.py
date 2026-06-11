"""Manejo de errores coherente para toda la API de Essenz.

Todas las respuestas de error siguen el mismo sobre (envelope):

{
    "success": false,
    "error": {
        "code": "validation_error",
        "message": "Los datos enviados no son válidos.",
        "details": { "email": ["Este campo es requerido."] }
    }
}

Los servicios consumidores del ecosistema pueden confiar en esta forma.
"""
import logging

from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)

# Mensajes legibles por código HTTP cuando la excepción no trae uno útil
DEFAULT_MESSAGES = {
    400: "Los datos enviados no son válidos.",
    401: "Credenciales de autenticación no provistas o inválidas.",
    403: "No tienes permiso para realizar esta acción.",
    404: "El recurso solicitado no existe.",
    405: "Método HTTP no permitido para este recurso.",
    429: "Demasiadas solicitudes. Intenta de nuevo más tarde.",
    500: "Error interno del servidor.",
}


def essenz_exception_handler(exc, context):
    """Envuelve la respuesta de error estándar de DRF en el envelope Essenz."""
    response = drf_exception_handler(exc, context)

    # Excepción no controlada: DRF devuelve None y Django responde 500.
    # La dejamos pasar (Django/Sentry la registran), pero la logueamos.
    if response is None:
        logger.exception("Excepción no controlada en %s", context.get("view"))
        return None

    status_code = response.status_code
    detail = response.data

    # DRF a veces devuelve {"detail": "..."} y otras un dict de campos
    if isinstance(detail, dict) and "detail" in detail and len(detail) == 1:
        message = str(detail["detail"])
        details = None
    elif isinstance(detail, (list, dict)):
        message = DEFAULT_MESSAGES.get(status_code, "Se produjo un error.")
        details = detail
    else:
        message = str(detail)
        details = None

    error_code = getattr(exc, "default_code", None) or "error"

    response.data = {
        "success": False,
        "error": {
            "code": error_code,
            "message": message,
            "details": details,
        },
    }
    return response
