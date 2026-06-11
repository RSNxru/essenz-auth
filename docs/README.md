# Documentación de Essenz Auth

Servicio centralizado de autenticación del ecosistema Essenz — **Nivel 1 (Fundación)**.

| Documento | Contenido |
|---|---|
| [01 · Arquitectura](01-arquitectura.md) | Qué es, stack, estructura del proyecto, modelo de datos y decisiones de diseño |
| [02 · Referencia de la API](02-api.md) | Todos los endpoints con ejemplos de petición y respuesta, formato de errores, tokens |
| [03 · Guía de pruebas](03-guia-de-pruebas.md) | Cómo probar paso a paso: Swagger, admin, PowerShell y los tests automatizados |
| [04 · Operaciones](04-operaciones.md) | Levantar el entorno, comandos del día a día, variables de entorno y solución de problemas |

## Vista rápida

- **URL base (desarrollo):** `http://localhost:8000`
- **Documentación interactiva:** [/api/docs/](http://localhost:8000/api/docs/) (Swagger) · [/api/redoc/](http://localhost:8000/api/redoc/) (ReDoc)
- **Panel de administración:** [/admin/](http://localhost:8000/admin/)
- **Healthcheck:** [/health/](http://localhost:8000/health/)
- **Tests:** `docker compose exec web python manage.py test apps` → 17 tests, todos en verde
