# Essenz Auth

Servicio centralizado de autenticación del ecosistema **Essenz** (Nivel 1 — Fundación).
Emite JSON Web Tokens (JWT) que el resto de los servicios del ecosistema validan
de forma autónoma leyendo los claims (`email`, `full_name`, `roles`).

> **Documentación completa en [`docs/`](docs/README.md)**: arquitectura y diagramas,
> referencia de la API con ejemplos, guía de pruebas con capturas y manual de operaciones.

## Stack

- Django 5 + Django REST Framework
- PostgreSQL 16
- JWT (djangorestframework-simplejwt, con rotación y blacklist de refresh tokens)
- OpenAPI 3 / Swagger (drf-spectacular)
- Docker + Docker Compose

## Estructura

```
essenz-auth/
├── config/                  # Proyecto Django (enrutamiento, WSGI/ASGI)
│   └── settings/            # Settings particionados: base / development / production
├── apps/
│   ├── core/                # Transversal: exception handler, healthcheck
│   └── users/               # Dominio de identidad: User, Role, Profile, auth API
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Primer arranque

```bash
# 1. Variables de entorno
cp .env.example .env          # En PowerShell: Copy-Item .env.example .env

# 2. Construir y levantar (aplica migraciones automáticamente)
docker compose up --build -d

# 3. Generar las migraciones iniciales de la app users (solo la primera vez)
docker compose exec web python manage.py makemigrations users
docker compose exec web python manage.py migrate

# 4. Sembrar roles base y crear superusuario
docker compose exec web python manage.py seed_roles
docker compose exec web python manage.py createsuperuser
```

## Tests

```bash
docker compose exec web python manage.py test apps
```

## URLs

| URL | Descripción |
|---|---|
| `http://localhost:8000/api/docs/` | Swagger UI (documentación viva) |
| `http://localhost:8000/api/redoc/` | ReDoc |
| `http://localhost:8000/api/schema/` | Esquema OpenAPI 3 (YAML) |
| `http://localhost:8000/admin/` | Admin de Django |
| `http://localhost:8000/health/` | Healthcheck (app + DB) |

## API v1

| Método | Endpoint | Auth | Descripción |
|---|---|---|---|
| POST | `/api/v1/auth/register/` | Pública | Registro de usuario |
| POST | `/api/v1/auth/login/` | Pública | Login → `access` + `refresh` + datos del usuario |
| POST | `/api/v1/auth/refresh/` | Pública | Renovar access token |
| POST | `/api/v1/auth/logout/` | Bearer | Invalidar el refresh token (blacklist) |
| GET | `/api/v1/auth/me/` | Bearer | Usuario autenticado actual |
| POST | `/api/v1/auth/change-password/` | Bearer | Cambiar contraseña (revoca todas las sesiones) |

### Formato de error estándar

Todas las respuestas de error de la API siguen el mismo envelope:

```json
{
  "success": false,
  "error": {
    "code": "validation_error",
    "message": "Los datos enviados no son válidos.",
    "details": { "email": ["Este campo es requerido."] }
  }
}
```
