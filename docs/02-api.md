# 02 · Referencia de la API

URL base en desarrollo: `http://localhost:8000`. Todos los endpoints de negocio cuelgan de `/api/v1/auth/`.

La fuente de verdad siempre actualizada es la documentación viva: **[/api/docs/](http://localhost:8000/api/docs/)** (se genera sola desde el código en cada arranque).

![Swagger UI](img/swagger-ui.png)

## El ciclo de vida de los tokens

![Flujo JWT](img/flujo-jwt.svg)

| Token | Duración | Para qué sirve |
|---|---|---|
| `access` | 15 minutos | Se envía en cada petición: `Authorization: Bearer <access>` |
| `refresh` | 7 días | Solo sirve para pedir nuevos access en `/refresh/`. Rota en cada uso y el anterior se invalida |

El `access` lleva dentro (verificable en [jwt.io](https://jwt.io)):

```json
{
  "token_type": "access",
  "exp": 1781234567,
  "user_id": "4d23ccab-cf3b-4ed1-8c0b-2b9cf63305a4",
  "email": "ana@essenz.com",
  "full_name": "Ana García",
  "roles": ["manager"]
}
```

## Endpoints

### POST `/api/v1/auth/register/` — registro · público

```json
// Petición
{
  "email": "ana@essenz.com",
  "first_name": "Ana",
  "last_name": "García",
  "password": "EssenzSecure2026!",
  "password_confirm": "EssenzSecure2026!"
}
```

```json
// Respuesta 201
{
  "success": true,
  "data": {
    "id": "4d23ccab-cf3b-4ed1-8c0b-2b9cf63305a4",
    "email": "ana@essenz.com",
    "first_name": "Ana",
    "last_name": "García",
    "roles": [],
    "profile": { "phone": "", "job_title": "", "department": "", "avatar": "", "birth_date": null, "timezone": "UTC" },
    "is_active": true,
    "date_joined": "2026-06-11T02:00:30.409721Z"
  }
}
```

Errores 400: contraseñas que no coinciden, contraseña débil (mínimo 8 caracteres, no totalmente numérica, no común), email duplicado. El detalle llega en `error.details` campo por campo.

### POST `/api/v1/auth/login/` — login · público

```json
// Petición
{ "email": "ana@essenz.com", "password": "EssenzSecure2026!" }
```

```json
// Respuesta 200
{
  "access": "eyJhbGciOiJIUzI1...",
  "refresh": "eyJhbGciOiJIUzI1...",
  "user": { "id": "...", "email": "ana@essenz.com", "roles": [...], "profile": {...} }
}
```

Devolver `user` junto a los tokens evita que el frontend haga una segunda llamada a `/me/` tras el login. Errores: 401 con credenciales malas o usuario inactivo (mismo mensaje en ambos casos — no se revela cuál de los dos falló).

### POST `/api/v1/auth/refresh/` — renovar access · público

```json
// Petición                                  // Respuesta 200
{ "refresh": "eyJ..." }                      { "access": "eyJ...", "refresh": "eyJ..." }
```

Por la rotación, la respuesta incluye también un **refresh nuevo**: guárdalo y descarta el anterior (que queda en blacklist). Un refresh ya usado, expirado o invalidado responde 401.

### GET `/api/v1/auth/me/` — usuario actual · requiere Bearer

Sin cuerpo. Devuelve la identidad del dueño del token (mismo formato `data` que el registro). Es el endpoint que un frontend llama al cargar para saber quién está conectado.

### POST `/api/v1/auth/logout/` — cerrar sesión · requiere Bearer

```json
// Petición                                  // Respuesta 200
{ "refresh": "eyJ..." }                      { "success": true, "data": { "detail": "Sesión cerrada correctamente." } }
```

Mete el refresh en la blacklist: ya no puede renovar sesión. El access vigente sigue siendo válido hasta su expiración natural (máximo 15 minutos) — es la naturaleza de los JWT y la razón de que el access dure poco.

### POST `/api/v1/auth/change-password/` — cambiar contraseña · requiere Bearer

```json
// Petición
{
  "current_password": "EssenzSecure2026!",
  "new_password": "NuevaClave2026!",
  "new_password_confirm": "NuevaClave2026!"
}
```

Valida la contraseña actual, aplica las políticas de Django a la nueva y **revoca todos los refresh tokens del usuario** (todas las sesiones abiertas quedan cerradas). El usuario debe volver a hacer login.

### GET `/health/` — healthcheck · público

```json
{ "service": "essenz-auth", "status": "ok", "database": true }
```

Responde 200 si la app y la base de datos están bien, 503 si la base no responde. Pensado para balanceadores y orquestadores.

## Formato de error estándar

**Toda** respuesta de error de la API tiene la misma forma — los consumidores escriben un solo manejador:

```json
{
  "success": false,
  "error": {
    "code": "validation_error",
    "message": "Los datos enviados no son válidos.",
    "details": { "email": ["usuario con este correo electrónico ya existe."] }
  }
}
```

| HTTP | `code` típico | Cuándo |
|---|---|---|
| 400 | `invalid`, `parse_error` | Datos inválidos o JSON malformado. `details` trae el campo exacto |
| 401 | `not_authenticated`, `no_active_account`, `token_not_valid` | Sin token, credenciales malas, o token expirado/blacklisted |
| 403 | `permission_denied` | Token válido pero sin permiso para esa acción |
| 404 | `not_found` | El recurso no existe |
| 429 | `throttled` | Límite de velocidad: 60/min anónimo, 1000/min autenticado |

## ReDoc — vista alternativa de la documentación

Para lectura (en lugar de pruebas), `/api/redoc/` muestra la misma especificación en formato de tres columnas:

![ReDoc](img/redoc.png)

El esquema OpenAPI 3 crudo está en `/api/schema/` — útil para generar clientes automáticamente (TypeScript, Postman, etc.).
