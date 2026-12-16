# PoC: autorización contextual contra BOLA/IDOR en una API REST

Trabajo Calificado 2, Seguridad de Software (CBS07), UNI. Caso 1.

> **Advertencia.** Este repositorio contiene una versión **vulnerable a propósito** (puerto 8001). Úsalo solo en tu máquina, con los datos ficticios incluidos. Los puertos se publican únicamente en `127.0.0.1`.

## Qué hay

Una API de una plataforma financiera ficticia (documentos, cuentas y movimientos), en tres versiones que solo difieren en el control de acceso:

| Puerto | Modo | Control |
|---|---|---|
| 8001 | `none` | Solo autenticación: **vulnerable**, línea base |
| 8002 | `rbac` | Autenticación y rol |
| 8003 | `hybrid` | Autenticación, rol y políticas contextuales en OPA (P1 a P6) |

- `api/app.py`: API en FastAPI. Toda ruta con id de objeto pasa por una sola función (PEP).
- `opa/policy.rego`: política de autorización (PDP).
- `db/init.sql`: esquema y datos ficticios.
- `pruebas/humo.sh`: prueba rápida de los mismos casos en los tres modos.
- `logs/`: registro de decisiones en JSON Lines (se crea al usar la API).

## Cómo ejecutarlo

Requiere Docker con Compose. En Windows con Docker dentro de WSL, desde PowerShell en esta carpeta:

```powershell
wsl -d Ubuntu -- docker compose up -d --build
wsl -d Ubuntu -- bash pruebas/humo.sh
```

Usuarios ficticios: `ana`, `beto`, `carla`, `fabio`, `diego`, `elena`; contraseña `demo` para todos (proveedor de identidad simulado).

```bash
curl -s -X POST localhost:8003/login -H 'Content-Type: application/json' -d '{"sub":"ana","password":"demo"}'
curl -s localhost:8003/documentos/2 -H "Authorization: Bearer <token>"   # documento de Beto: 404 en 8003, 200 en 8001
```

`POST /reset` restaura los datos ficticios.

## Frontend (demo Break & Repair)

Abre http://localhost:8001, http://localhost:8002 o http://localhost:8003 en el navegador (también con 127.0.0.1). La API sirve una sola página, `api/static/index.html` (HTML y JS plano, sin frameworks ni compilación):

1. **Sesión**: elegir usuario, iniciar sesión (`POST /login`; el JWT queda solo en memoria) y ver "Mis recursos" (`GET /me`). En el modo `none` aparece un banner rojo de versión vulnerable.
2. **Solicitud**: GET, PATCH o DELETE a `/{coleccion}/{id}` en ese puerto; verde = permitido (2xx), rojo = denegado.
3. **Comparar las tres versiones**: la misma solicitud a 8001, 8002 y 8003 lado a lado. Comparten la base de datos, así que antes de cada PATCH o DELETE se llama a `/reset`.
4. **Escenarios rápidos**: BOLA de diego (P6), beto borra el documento 1 (P1), elena con ticket de otra org (P6), fabio suspendido (P4), ana y el documento cerrado 4 (P5) y enumeración de ids 1 a 10.

Para comparar puertos la API habilita CORS solo para `http://localhost:800x` y `http://127.0.0.1:800x` (lista explícita en `app.py`, nunca `*`).

*En construcción: generador de solicitudes y resultados experimentales.*
