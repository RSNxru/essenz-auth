<img src=".github/banner.png" alt="Essenz Auth: identidad y sesiones JWT para todos los servicios" width="100%">

# Essenz Auth

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=flat-square&logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)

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

## El ecosistema Essenz

| Repositorio | Qué hace |
| --- | --- |
| [essenz-master-orchestrator](https://github.com/RSNxru/essenz-master-orchestrator) | Gateway y Docker Compose que levantan los tres servicios |
| **essenz-auth** (este repositorio) | Usuarios, roles y tokens JWT |
| [essenz-notifications](https://github.com/RSNxru/essenz-notifications) | Envío por Email, Telegram, Discord y WhatsApp |
| [essenz-events](https://github.com/RSNxru/essenz-events) | Registro y procesamiento asíncrono de eventos |
| [essenz-securescan](https://github.com/RSNxru/essenz-securescan) | Escáner de dependencias vulnerables |
| [essenz-portal](https://github.com/RSNxru/essenz-portal) | Landing y acceso a los proyectos |

---

Hecho por [Jesús Ríos Valdivia](https://github.com/RSNxru). Más proyectos en [nxru.me](https://www.nxru.me).
