# 04 · Operaciones

## Requisitos

- **Docker Desktop** instalado y **abierto** (si los comandos `docker` fallan con "cannot connect to the daemon", es que Docker Desktop no está corriendo — ábrelo y espera al ícono verde).
- Nada más: Python, Django y PostgreSQL viven dentro de los contenedores.

## Primer arranque (máquina nueva)

```powershell
cd essenz-auth

# 1. Variables de entorno
Copy-Item .env.example .env       # revisa los valores si quieres cambiarlos

# 2. Construir imágenes y levantar (aplica migraciones automáticamente)
docker compose up --build -d

# 3. Sembrar los roles base (admin, manager, employee, auditor) — idempotente
docker compose exec web python manage.py seed_roles

# 4. Crear el superusuario del admin (interactivo)
docker compose exec web python manage.py createsuperuser
```

Verificación: `http://localhost:8000/health/` debe responder `{"service": "essenz-auth", "status": "ok", "database": true}`.

## Comandos del día a día

| Comando | Qué hace |
|---|---|
| `docker compose up -d` | Enciende todo (web + db). Migra solo al arrancar |
| `docker compose down` | Apaga los contenedores. **Los datos persisten** en el volumen |
| `docker compose ps` | Estado de los contenedores (deben decir "Up") |
| `docker compose logs web -f` | Logs de la aplicación en vivo (Ctrl+C para salir) |
| `docker compose exec web python manage.py test apps` | Corre los 17 tests |
| `docker compose exec web python manage.py makemigrations` | Genera migraciones tras cambiar un modelo |
| `docker compose exec web python manage.py migrate` | Aplica migraciones pendientes |
| `docker compose exec web python manage.py shell` | Consola Python con Django cargado |
| `docker compose exec web python manage.py changepassword <email>` | Cambia la contraseña de un usuario |
| `docker compose up --build -d` | Reconstruir — solo si cambió `requirements.txt` o el `Dockerfile` |

**Hot reload:** el código está montado como volumen dentro del contenedor. Editar un `.py` recarga el servidor solo — no hace falta reiniciar ni reconstruir nada.

## Variables de entorno (`.env`)

| Variable | Default (dev) | Qué controla |
|---|---|---|
| `DJANGO_SECRET_KEY` | placeholder | Firma de los JWT y de las sesiones. **Cambiarla invalida todos los tokens emitidos.** En producción: larga, aleatoria y secreta |
| `DJANGO_DEBUG` | `True` | Páginas de error detalladas. **Jamás `True` en producción** |
| `DJANGO_SETTINGS_MODULE` | `config.settings.development` | Qué settings cargar (`...production` al desplegar) |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Dominios desde los que se acepta tráfico |
| `POSTGRES_DB / _USER / _PASSWORD` | `essenz_auth / essenz / …` | Credenciales de la base. La contraseña de dev no sirve para producción |
| `POSTGRES_HOST` | `db` | El nombre del servicio en docker-compose (no cambiar en dev) |
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | `15` | Duración de la "pulsera" |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | `7` | Duración del "ticket de re-emisión" |
| `CORS_ALLOWED_ORIGINS` | localhost:3000, :5173 | Orígenes de frontend permitidos (en dev se permite todo) |

Tras cambiar el `.env`: `docker compose up -d` (recrea el contenedor con los valores nuevos).

## Flujo de trabajo con modelos

Cuando cambies algo en `models.py`:

```powershell
docker compose exec web python manage.py makemigrations   # genera el archivo de migración
docker compose exec web python manage.py migrate          # lo aplica a la base
docker compose exec web python manage.py test apps        # confirma que nada se rompió
git add . ; git commit -m "describe el cambio"             # la migración SIEMPRE se commitea
```

## Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `cannot connect to the Docker daemon` | Docker Desktop cerrado | Abrir Docker Desktop, esperar, reintentar |
| Una URL no carga | Contenedores apagados | `docker compose ps` y luego `docker compose up -d` |
| `web` se reinicia en bucle | Error de Python al arrancar | `docker compose logs web --tail 50` y leer el traceback final |
| `Dependency on app with no migrations` | Modelo nuevo sin migración | `docker compose run --rm web python manage.py makemigrations` |
| Todo responde 401 de repente | El access expiró (15 min) | Hacer login de nuevo |
| 429 `throttled` | Demasiadas peticiones anónimas (60/min) | Esperar un minuto, o autenticarse |
| `parse_error` con tildes desde PowerShell | PowerShell 5.1 envía Latin-1 | Enviar el cuerpo como bytes UTF-8 |
| Cambié el `.env` y no pasa nada | El contenedor sigue con valores viejos | `docker compose up -d` para recrearlo |

## Respaldo y restauración de la base (desarrollo)

```powershell
# Respaldo a un archivo SQL
docker compose exec db pg_dump -U essenz essenz_auth > respaldo.sql

# Restauración
Get-Content respaldo.sql | docker compose exec -T db psql -U essenz essenz_auth
```

Para borrar **todo** y partir de cero (destructivo — borra usuarios y tokens):

```powershell
docker compose down -v        # la bandera -v elimina el volumen de datos
docker compose up -d
docker compose exec web python manage.py seed_roles
docker compose exec web python manage.py createsuperuser
```

## Checklist antes de producción (pendiente — Nivel 2+)

- [ ] `DJANGO_SETTINGS_MODULE=config.settings.production` y `DJANGO_DEBUG=False`
- [ ] `DJANGO_SECRET_KEY` nueva, larga y fuera del repositorio
- [ ] Contraseña fuerte de PostgreSQL; no exponer el puerto 5432 al host
- [ ] Gunicorn en lugar de `runserver` (ya está en requirements)
- [ ] HTTPS delante (el settings de producción ya exige SSL)
- [ ] Considerar migrar JWT de HS256 a RS256 (clave pública para los demás servicios)
- [ ] Respaldos automáticos de la base de datos
