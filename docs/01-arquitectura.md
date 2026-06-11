# 01 · Arquitectura

## Qué es Essenz Auth

Essenz Auth es el **servicio de identidad** del ecosistema Essenz: la única pieza que conoce las contraseñas de los usuarios. Su responsabilidad es una sola — responder "¿quién es esta persona y qué roles tiene?" — y entregar esa respuesta firmada criptográficamente en forma de **JSON Web Tokens (JWT)**.

Los demás servicios del ecosistema (Nivel 2 en adelante) **no necesitan llamar a Essenz Auth en cada petición**: verifican la firma del token con la clave compartida y leen los roles que vienen dentro. Eso hace que la autenticación escale sin convertir a este servicio en un cuello de botella.

## Stack tecnológico

| Componente | Tecnología | Rol |
|---|---|---|
| Framework web | Django 5.2 | ORM, admin, migraciones, seguridad base |
| API REST | Django REST Framework 3.16 | Serialización, permisos, throttling |
| Tokens | djangorestframework-simplejwt | Emisión/validación JWT, rotación, blacklist |
| Base de datos | PostgreSQL 16 | Persistencia (usuarios, roles, perfiles, tokens) |
| Documentación | drf-spectacular | OpenAPI 3 generado desde el código (Swagger/ReDoc) |
| Contenedores | Docker + Docker Compose | Entorno reproducible: web + db |

## Diagrama de arquitectura

![Arquitectura](img/arquitectura.svg)

Dos contenedores en una red interna de Docker:

- **`essenz_auth_web`** — la aplicación Django. En desarrollo corre `runserver` con el código del host montado como volumen (`.:/app`), así que cualquier cambio en un `.py` recarga el servidor automáticamente.
- **`essenz_auth_db`** — PostgreSQL 16 con un *healthcheck*: el contenedor web no arranca hasta que la base responde, y al arrancar aplica las migraciones pendientes.
- Los datos viven en el volumen `essenz_auth_pgdata`, por lo que **apagar los contenedores no borra nada**.

## Estructura del proyecto

```
essenz-auth/
├── config/                     # El "proyecto" Django
│   ├── settings/
│   │   ├── base.py             # Todo lo común (DRF, JWT, DB, Swagger, logging)
│   │   ├── development.py      # Permisivo: DEBUG, CORS abierto
│   │   └── production.py       # Endurecido: HTTPS, HSTS, cookies seguras
│   ├── urls.py                 # Enrutamiento raíz (APIs versionadas en /api/v1/)
│   ├── wsgi.py / asgi.py
├── apps/
│   ├── core/                   # Transversal a todo el servicio
│   │   ├── exceptions.py       # Manejador de errores con envelope estándar
│   │   └── views.py            # Healthcheck (app + base de datos)
│   └── users/                  # El dominio de identidad
│       ├── models.py           # User, Role, Profile
│       ├── managers.py         # UserManager (login por email)
│       ├── serializers.py      # Registro, login con claims, logout, contraseña
│       ├── views.py            # Los 6 endpoints de auth
│       ├── signals.py          # Crea el Profile al crear un User
│       ├── admin.py            # Panel de administración
│       ├── tests/              # 17 tests de integración
│       └── management/commands/seed_roles.py
├── docs/                       # Esta documentación
├── Dockerfile                  # Imagen de desarrollo (python:3.12-slim, no-root)
├── docker-compose.yml          # web + db
├── requirements.txt
└── .env.example                # Plantilla de variables (copiar a .env)
```

La regla de modularidad: `config/` define *cómo corre* el servicio, `apps/core/` define *cómo se comporta* toda API del ecosistema, y `apps/users/` es el *dominio de negocio* de este servicio. Los servicios futuros copiarán este mismo esqueleto cambiando solo el dominio.

## Modelo de datos

![Modelo de datos](img/modelo-datos.svg)

### `User` — la cuenta

- **UUID como clave primaria**: los IDs viajarán entre servicios del ecosistema; un UUID no revela cuántos usuarios existen ni permite adivinar IDs vecinos, a diferencia de un contador 1, 2, 3…
- **El email es el login** — no existe el campo `username`. En un entorno empresarial el correo es el identificador natural.
- **`is_active` como bloqueo suave**: las cuentas se desactivan, no se borran. Un usuario inactivo no puede hacer login pero su historial se conserva.

### `Role` — autorización a nivel ecosistema

Relación muchos-a-muchos con `User`: una persona puede ser `manager` y `auditor` a la vez. Los cuatro roles base (`admin`, `manager`, `employee`, `auditor`) se crean con el comando `seed_roles`. Lo importante: **los roles viajan dentro del JWT**, así que cualquier servicio puede autorizar sin consultar la base de datos de auth.

### `Profile` — la persona detrás de la cuenta

Datos que no afectan la autenticación (teléfono, puesto, departamento, zona horaria). Está separado de `User` para mantener la tabla de autenticación pequeña y estable. Una señal `post_save` lo crea automáticamente, de modo que `user.profile` **siempre existe** — el código consumidor nunca necesita comprobar si hay perfil.

## Decisiones de diseño

| Decisión | Por qué |
|---|---|
| JWT con claims de roles (`email`, `full_name`, `roles`) | Los servicios del Nivel 2+ autorizan leyendo el token, sin round-trip a auth |
| Access de 15 min + refresh de 7 días con **rotación y blacklist** | Un access robado caduca rápido; un refresh usado se invalida y el logout es real |
| Envelope de error único (`{success, error: {code, message, details}}`) | Todos los consumidores manejan errores con un solo código de cliente |
| `IsAuthenticated` como permiso por defecto en DRF | Seguro por defecto: un endpoint público debe declararse explícitamente |
| Throttling (60/min anónimo, 1000/min autenticado) | Frena fuerza bruta sobre login/register desde el día uno |
| APIs versionadas bajo `/api/v1/` | Se puede evolucionar a v2 sin romper a los consumidores |
| Settings particionados (base/dev/prod) | Producción endurecida (HSTS, SSL redirect) sin tocar el día a día de desarrollo |
| Cambio de contraseña revoca todos los refresh tokens | Un token robado no sobrevive al cambio de contraseña |
