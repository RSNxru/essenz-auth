# 03 · Guía de pruebas

Hay cuatro formas de probar Essenz Auth, de la más visual a la más automatizada. Requisito común: el servicio encendido (`docker compose up -d`; ver [Operaciones](04-operaciones.md)).

---

## Forma 1 · Swagger UI — probar la API desde el navegador

Abre **`http://localhost:8000/api/docs/`**. Cada fila es un endpoint: verde = `POST` (enviar datos), azul = `GET` (pedir datos). El candado indica que requiere autenticación.

![Swagger UI](img/swagger-ui.png)

### Crear un usuario

1. Clic en la fila `POST /api/v1/auth/register/` → botón **"Try it out"**.
2. Reemplaza el JSON de ejemplo:
   ```json
   {
     "email": "prueba@essenz.cl",
     "first_name": "Usuario",
     "last_name": "Prueba",
     "password": "MiClaveSegura2026!",
     "password_confirm": "MiClaveSegura2026!"
   }
   ```
3. Clic en **"Execute"** → en "Server response" debe aparecer **Code 201** con `"success": true`.

### Hacer login y autorizarse

1. Abre `POST /api/v1/auth/login/` → "Try it out" → pega el email y la contraseña → "Execute".
2. De la respuesta, **copia el valor de `access`** (el texto largo que empieza con `eyJ`, sin comillas).
3. Arriba a la derecha de la página, clic en el botón **"Authorize"** (candado) → pega el token → "Authorize" → "Close".
4. Desde ahora Swagger envía tu token automáticamente: prueba `GET /api/v1/auth/me/` y verás tus propios datos.

### Probar los errores (también son parte del contrato)

- `/me/` después de "Authorize → Logout" → **401** con `"code": "not_authenticated"`.
- Login con contraseña equivocada → **401**.
- Registro con `"password": "123"` → **400** con el motivo en `error.details.password`.

> El token `access` dura **15 minutos**. Si a mitad de las pruebas todo empieza a responder 401, no es un error: haz login de nuevo y reautoriza.

---

## Forma 2 · Panel de administración — gestionar usuarios con clics

Entra a **`http://localhost:8000/admin/`** con el superusuario.

![Login del admin](img/admin-login.png)

El panel muestra tres secciones: la autenticación clásica de Django, la **lista negra de tokens** (los refresh invalidados por logout/cambio de contraseña) y **Usuarios Essenz** con usuarios, roles y perfiles:

![Dashboard del admin](img/admin-dashboard.png)

### Asignar un rol a un usuario

1. Clic en **Usuarios** → clic en el email del usuario.
2. En la sección "Roles Essenz", pasa un rol de la caja izquierda ("disponibles") a la derecha ("elegidos") con la flecha.
3. Botón **"Grabar"** al final de la página.

![Detalle de usuario en el admin](img/admin-usuario-detalle.png)

En esta misma pantalla puedes editar el perfil (teléfono, puesto, departamento), desmarcar **"Activo"** para bloquear la cuenta sin borrarla, o restablecer la contraseña.

### Comprobar que el rol viaja en el token

El rol se incrusta en el JWT **al momento del login**. Después de asignarlo:

1. Haz login otra vez en Swagger con ese usuario y copia el nuevo `access`.
2. Pégalo en [jwt.io](https://jwt.io) → en el panel derecho verás `"roles": ["manager"]`.

Eso es lo que los servicios del Nivel 2 leerán para autorizar sin llamar a este servicio.

---

## Forma 3 · PowerShell — como lo usaría otro programa

Pega los bloques **uno a la vez**, en orden.

```powershell
# 1. Login — la respuesta queda en la variable $login
$login = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/login/" -Method Post -Body '{"email": "prueba@essenz.cl", "password": "MiClaveSegura2026!"}' -ContentType "application/json"
$login.user      # ver los datos del usuario
```

```powershell
# 2. Llamada autenticada — el token va en la cabecera Authorization
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/me/" -Headers @{ Authorization = "Bearer $($login.access)" }
```

```powershell
# 3. La misma llamada SIN token → error 401 (correcto: sin pulsera no se entra)
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/me/"
```

```powershell
# 4. Renovar el access (lo que un frontend hace solo cada 15 minutos)
$nuevo = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/refresh/" -Method Post -Body "{`"refresh`": `"$($login.refresh)`"}" -ContentType "application/json"
```

```powershell
# 5. Logout — quema el refresh; reintentarlo en el paso 4 dará 401
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/logout/" -Method Post -Body "{`"refresh`": `"$($nuevo.refresh)`"}" -ContentType "application/json" -Headers @{ Authorization = "Bearer $($login.access)" }
```

> Nota de PowerShell 5.1: si envías texto con tildes o eñes en el cuerpo, conviértelo a UTF-8 primero (`[System.Text.Encoding]::UTF8.GetBytes($body)`) o el servidor responderá `parse_error`.

---

## Forma 4 · Tests automatizados — la red de seguridad

La suite vive en [`apps/users/tests/test_auth_api.py`](../apps/users/tests/test_auth_api.py) y se ejecuta con:

```bash
docker compose exec web python manage.py test apps
```

Resultado esperado:

```
Found 17 test(s).
Creating test database for alias 'default'...
.................
----------------------------------------------------------------------
Ran 17 tests in 13.577s

OK
```

Los tests corren contra una **base de datos temporal** que se crea y destruye en cada ejecución — nunca tocan tus datos reales.

### Qué cubre cada test

| Grupo | Test | Verifica |
|---|---|---|
| Registro | `test_register_creates_user_with_profile` | 201, perfil auto-creado, contraseña hasheada |
| | `test_register_rejects_password_mismatch` | 400 si las contraseñas no coinciden |
| | `test_register_rejects_weak_password` | 400 con contraseña débil (políticas de Django) |
| | `test_register_rejects_duplicate_email` | 400 si el email ya existe |
| Login | `test_login_returns_tokens_and_user` | Devuelve access + refresh + datos del usuario |
| | `test_access_token_contains_essenz_claims` | El JWT lleva `email` y `roles` dentro |
| | `test_login_with_wrong_password_returns_401_envelope` | 401 con el envelope estándar |
| | `test_inactive_user_cannot_login` | Cuenta desactivada → 401 |
| Sesión | `test_me_requires_token` | `/me/` sin token → 401 |
| | `test_me_returns_current_user` | `/me/` con token → identidad correcta |
| | `test_refresh_returns_new_access_token` | El refresh emite un access nuevo |
| | `test_logout_blacklists_refresh_token` | Tras logout, el refresh ya no renueva (401) |
| | `test_logout_with_garbage_token_returns_400` | Token basura → 400 con detalle |
| Contraseña | `test_change_password_succeeds_and_revokes_sessions` | Cambia la clave y revoca todas las sesiones |
| | `test_rejects_wrong_current_password` | 400 si la contraseña actual no es la correcta |
| | `test_requires_authentication` | Sin token → 401 |
| Infra | `test_health_endpoint_is_public` | `/health/` responde sin autenticación |

**Regla del proyecto:** cualquier cambio en `apps/` debe pasar la suite completa antes de commitearse. Si agregas un endpoint, agrega sus tests en el mismo commit.
