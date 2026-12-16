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

*En construcción: frontend, generador de solicitudes y resultados experimentales.*
