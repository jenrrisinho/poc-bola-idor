# Reglas de negocio y contrato común

Fuente única para los dos: Carlos escribe el Rego desde aquí, y Anderson escribe Π\* (resultados esperados) desde aquí, sin ver el Rego. Si algo no está claro, se aclara **en este archivo** antes de programarlo. Versión 1, 16/12/2026.

## 1. Datos (todos ficticios)

- **Organizaciones**: `norte`, `sur` y `centro` (la tercera llega con los datos de medición, usuarios `u07` a `u40`).
- **Usuarios**: tienen `sub`, `roles` (`cliente` o `soporte`), `org` y `status` (`activo` o `suspendido`).
- **Recursos**: tienen `type`, `id`, `owner` (sub del dueño), `org` y `status`.

| Tipo | Acciones posibles | Estados |
|---|---|---|
| `documento` | leer, modificar, eliminar | `borrador`, `enviado`, `cerrado` |
| `cuenta` | leer, modificar (solo el alias) | `activa`, `cerrada` |
| `movimiento` | leer | sin estado; `owner` y `org` son los de su cuenta |

- **Tickets**: un ticket une a un usuario de soporte con un recurso y está `abierto` o `cerrado`. Para un movimiento, vale el ticket sobre su cuenta.
- Crear recursos queda fuera del alcance.

## 2. Reglas en lenguaje natural

**R1 — Rol (L1).** Un cliente puede leer, modificar y eliminar documentos; leer y modificar cuentas; y leer movimientos. Soporte solo puede leer los tres tipos. Lo que el rol no incluye se deniega.

**Permisos (L2).** Una solicitud que pasa R1 se permite solo si cumple al menos una de estas:
- **P1** El usuario es el dueño y la acción es leer o modificar.
- **P2** El usuario es el dueño, la acción es eliminar y el documento está en `borrador`.
- **P3** El usuario es de soporte, la acción es leer y tiene un ticket `abierto` sobre el recurso.

**Denegaciones (L3).** Aunque se cumpla un permiso, se deniega si:
- **P4** El usuario está `suspendido`.
- **P5** La acción es modificar o eliminar y el recurso está `cerrado` o `cerrada`.
- **P6** La organización del usuario es distinta de la del recurso.

**Falla segura (L4).** Si falta un atributo, el recurso no existe, OPA no responde o hay un error, se deniega.

**Decisión**: se permite solo si el token es válido, pasa R1, se cumple algún permiso y no aplica ninguna denegación.

## 3. Entrada y salida de OPA

Consulta: `POST http://opa:8181/v1/data/authz/decision`, con el paquete Rego `authz`.

```json
{"input": {
  "user":     {"sub": "ana", "roles": ["cliente"], "org": "norte", "status": "activo"},
  "action":   "leer",
  "resource": {"type": "documento", "id": 1, "owner": "ana", "org": "norte", "status": "borrador"},
  "ticket_open": false
}}
```

Respuesta: `{"result": {"allow": true, "reasons": ["P1"]}}`.
- `reasons` lista las reglas que aplicaron (permisos o denegaciones), para el registro y para la IA. Si R1 falla, incluye `"R1"`; si ningún permiso aplica, `"sin_permiso"`.
- La API valida el token, de modo que OPA recibe solo usuarios autenticados. Sus atributos vienen del token verificado y de la BD, nunca del cuerpo de la petición.
- Si `result` no llega o no tiene `allow`, la API lo toma como denegación.

## 4. Respuesta HTTP

| Caso | Código |
|---|---|
| Token ausente o inválido | 401 |
| Permitido | 200 |
| Denegado y el usuario es el dueño (por ejemplo, P4 o P5) | 403 |
| Denegado y no es el dueño, o el recurso no existe | 404 (no revela que existe) |
| OPA o la BD fallan | 503, y cuenta como denegación |

HTTP a acción: `GET` = leer, `PATCH` = modificar, `DELETE` = eliminar.

## 5. Registro de decisiones (JSON Lines)

Una línea por solicitud, que leen la medición y la IA:

```json
{"ts": "2026-12-17T10:00:00Z", "request_id": "…", "mode": "hybrid", "sub": "ana", "roles": ["cliente"], "user_org": "norte",
 "user_status": "activo", "method": "GET", "path": "/documentos/2", "action": "leer", "resource_type": "documento",
 "resource_id": 2, "owner": "beto", "resource_org": "norte", "resource_status": "borrador", "ticket_open": false,
 "allow": false, "reasons": ["sin_permiso"], "http_status": 404, "latency_ms": 3.2}
```

En los modos `none` y `rbac` se registran los mismos campos; `reasons` dice `"solo_auth"` o `"R1"`.

## 6. Casos mínimos que deben cumplirse

Primero, los 18 de la Tabla 11 del T1: Ana y Beto (clientes de `norte`), Carla (soporte de `norte`, con ticket abierto solo sobre el documento 1), documento 1 de Ana y documento 2 de Beto, ambos en borrador. Deben dar 7 permitidas y 11 denegadas.

Además, uno por regla:
- Ana elimina su documento `enviado` → deniega (P2 no aplica).
- Ana modifica su documento `cerrado` → deniega (P5).
- Un cliente suspendido lee lo suyo → deniega (P4).
- Elena (soporte de `sur`) con ticket abierto sobre un documento de `norte` lee → deniega (P6).
- Carla modifica el documento 1, aunque tiene ticket → deniega (R1).
- Ana modifica el alias de su cuenta → permite; Ana lee un movimiento de la cuenta de Beto → deniega.
