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
- `pruebas/humo.sh`: prueba rápida de los mismos casos en los tres modos; `pruebas/falla_opa.sh`: falla segura con OPA caído.
- `scripts/`, `VALIDACION.md`: validación independiente (Π\*, métricas, IA) de Anderson.
- `docs/`: reglas de negocio (`REGLAS.md`), ecuaciones, DFD, matriz manual de 30 casos, registros de ejemplo, capturas del Break & Repair (`capturas/`) y guion del video (`GUION_VIDEO.md`).
- `resultados/`: datos medidos y resultados calculados.
- `logs/`: registro de decisiones en JSON Lines (se crea al usar la API).

## Cómo ejecutarlo

Requiere Docker con Compose. En Windows con Docker dentro de WSL, desde PowerShell en esta carpeta:

```powershell
wsl -d Ubuntu -- docker compose up -d --build
wsl -d Ubuntu -- bash pruebas/humo.sh
```

Usuarios ficticios: `ana`, `beto`, `carla`, `fabio`, `diego`, `elena` y, para la medición, `u07` a `u40`; contraseña `demo` para todos (proveedor de identidad simulado).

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

## Mediciones

Scripts en `pruebas/`, solo con la biblioteca estándar de Python (no hace falta instalar nada en WSL). Se ejecutan en WSL desde esta carpeta, con `docker compose up -d` hecho y **sin usar la API en paralelo** (frontend, `humo.sh`), porque las tres versiones comparten la base de datos.

```bash
python3 pruebas/medir.py --semilla 2026 --n 9000 --inexistentes 300 --invalidos 300   # ~20 min
python3 pruebas/latencia.py --n 2000 --calentamiento 200
docker compose exec -T api-hybrid python - < pruebas/cobertura.py > resultados/cobertura.txt
```

### Datos de la medición

`db/init.sql` conserva las filas originales (ana a fabio, documentos 1 a 6, cuentas 1 a 4, movimientos 1 a 4, tickets 1 a 4) y agrega, con `generate_series` y aritmética fija (sin azar), datos ficticios: usuarios `u07` a `u40` en `norte`, `sur` y la nueva `centro` (clientes y soportes, 5 suspendidos), documentos 7 a 206, cuentas 5 a 64, movimientos 5 a 154 y tickets 5 a 84 (abiertos y cerrados, muchos de otra organización). Los usuarios originales no reciben recursos ni tickets nuevos.

### `medir.py`: matriz de solicitudes → `resultados/medicion.csv`

1. Lee de la BD (con `psql` en el contenedor `db`) los usuarios, el dueño de cada recurso y los tickets.
2. Arma con semilla fija `--n` combinaciones distintas (usuario, método, colección, id) con GET, PATCH y DELETE sobre las tres colecciones. La muestra está **estratificada por relación**: hasta la mitad sale de las combinaciones en que el usuario es dueño del recurso o tiene algún ticket sobre él, y el resto de las demás; sin esto casi no habría solicitudes legítimas. La relación es un dato de la BD, no una decisión: el script no sabe qué debería permitirse.
3. Agrega `--inexistentes` solicitudes a ids que no existen y `--invalidos` con token inválido, en cuatro variantes: sin token, texto basura, token alterado (otro `sub` sin volver a firmar) y token de otra API (firmado con otra clave).
4. Envía la lista, en el mismo orden, a 8001 (none), 8002 (rbac) y 8003 (hybrid). Inicia sesión en cada puerto con la contraseña `demo` y renueva los tokens cada 20 minutos.

**Estado compartido.** PATCH y DELETE cambian la BD que comparten los tres modos. Se eligió lo más simple: cada modo empieza con `POST /reset`, y después de **cada PATCH o DELETE que devuelve 2xx** se vuelve a llamar a `/reset` antes de la siguiente solicitud. Así toda solicitud, en todos los modos, ve exactamente los datos iniciales de `init.sql`. Cuesta tiempo (miles de resets en `none`), pero no exige razonar sobre qué cambios afectan a qué solicitudes.

Formato (una fila por solicitud y modo):

| Columna | Contenido |
|---|---|
| `modo` | `none`, `rbac` o `hybrid` |
| `usuario` | `sub` que hace la solicitud (con token inválido: el usuario cuyo token se usó o alteró) |
| `metodo` | `GET`, `PATCH` (cuerpo `{"titulo":"medicion","alias":"medicion"}`) o `DELETE` |
| `ruta` | `/documentos/7`, `/cuentas/12`, `/movimientos/40`… |
| `obtenido` | código HTTP recibido |
| `latencia_ms` | tiempo de ida y vuelta medido por el cliente |
| `grupo` | `muestra`, `id_inexistente` o `token_invalido:<variante>` |

**No hay columna `esperado`.** La agrega la función de Π\* de Anderson, escrita solo desde `docs/REGLAS.md` y `db/init.sql`, sin ver `app.py` ni `opa/policy.rego`: esa independencia es parte del diseño del experimento. E, L, FAR, FRR, Wilson y McNemar se calculan sobre el CSV ya etiquetado. `resultados/medicion_resumen.txt` guarda los parámetros, la duración, el número de resets y el recuento de códigos por modo.

### `latencia.py`: ΔT → `resultados/latencia.csv` y `latencia_resumen.txt`

GET de ana sobre sus propios recursos (documentos 1, 3 y 4; cuentas 1 y 4; movimientos 1 y 2), con calentamiento previo. En cada vuelta se pide la misma ruta a los tres modos en orden aleatorio, para que la carga de la máquina afecte a todos por igual. El resumen da media, P50, P95 y P99 por modo y ΔT = P95(modo) − P95(none). Columnas del CSV: `modo, i, ruta, obtenido, latencia_ms`.

### `cobertura.py`: Cauth → `resultados/cobertura.txt`

Se ejecuta dentro del contenedor de la API para importar `app.py` tal como corre. (1) Inspección estática: recorre `app.routes`, marca las rutas con id de objeto y comprueba que su endpoint es el PEP (`recurso`) y que este llama a `validar_token` y `decidir`. (2) Prueba dinámica: cada par método-colección con id, sin token y con token basura, debe dar 401 en los tres modos. Los métodos que no existen para un tipo (DELETE de cuentas, PATCH y DELETE de movimientos) responden 405 antes de leer datos y se listan aparte.

## Falla segura (L4): `pruebas/falla_opa.sh` → `resultados/falla_opa.txt`

Detiene el contenedor de OPA durante la prueba: con OPA caído, `hybrid` responde **503** a todo, incluso al dueño, y registra `reasons: ["error_pdp"]`. Al volver OPA, las respuestas regresan a 200 (dueña) y 404 (ajeno). Nunca permite por defecto.

## Validación independiente (Π\*, métricas e IA)

Detalle completo en [`VALIDACION.md`](VALIDACION.md). Π\* (`scripts/pi_estrella.py`) se escribió solo desde `docs/REGLAS.md` y `db/init.sql`, sin consultar `opa/policy.rego` ni `app.py`, y no usa los códigos HTTP como etiquetas. No requiere la API: convierte `init.sql` a SQLite en memoria.

```bash
# con Python 3.11-3.13 (o en un contenedor desechable python:3.13-slim)
python -m pip install -r requirements-validacion.txt
python scripts/reproducir.py
python -m pytest -q pruebas/test_validacion.py pruebas/test_datos_reales.py
```

`ejemplo_sintetico/` solo sirve para las pruebas del software de validación: **no** son resultados de la PoC.

## Resultados medidos

Solicitudes de `grupo = muestra` con acción disponible: 6387 distintas por modo (5782 no autorizadas y 605 legítimas según Π\*). Los 405, los ids inexistentes y los tokens inválidos se reportan aparte. Fuente: `resultados/validacion/metricas.csv`.

| | none | rbac | hybrid |
|---|---:|---:|---:|
| E (no autorizadas bloqueadas) | 0/5782 = 0 % | 783/5782 = 13,5 % | **5782/5782 = 100 %** |
| L (legítimas permitidas) | 605/605 | 605/605 | **605/605 = 100 %** |
| Wilson 95 % de E | [0; 0,07 %] | [12,7; 14,4 %] | **[99,93; 100 %]** |
| Wilson 95 % de L | [99,37; 100 %] | [99,37; 100 %] | [99,37; 100 %] |
| P95 de latencia, GET legítimos (ms) | 19,31 | 19,16 | 28,54 |

- McNemar sobre las no autorizadas: none frente a hybrid, 5782 pares discordantes; rbac frente a hybrid, 4999 (p < 10⁻¹⁰⁰⁰ en ambos).
- ΔT = P95(hybrid) − P95(none) = **+9,23 ms** (prueba de latencia separada, no el P95 de toda la medición).
- Cauth = **6/6** rutas y métodos con id pasan por el PEP; 36/36 pruebas sin token dan 401.
- IA (Isolation Forest sobre los registros de ejemplo): 46 VP, 3 FP, 13 VN y 3 FN. Los FN son los intentos de fabio suspendido, que P4 bloquea igual: la IA recomienda, no decide.

## Diferencias con el T1

| T1 | PoC (T2) | Motivo |
|---|---|---|
| Dominio de pedidos, estado «facturado» | Documentos, cuentas y movimientos; estado «cerrado»/«cerrada» | Dominio financiero aprobado para el T2 (14/12/2026) |
| Políticas P1 a P5 | Además R1 (RBAC explícita), P6 (organización distinta) y L4 (`faltan_atributos`, `error_pdp`) | Aislamiento entre organizaciones y falla segura explícita |
| Movimientos no previstos | Heredan dueño, organización y ticket de su cuenta; solo lectura | Modelo de datos financiero |
| Acción «crear» | Fuera de alcance | Ninguna política del T1 la cubre |
| IdP real, JWT RS256 con JWKS y rotación | IdP simulado (`/login`, contraseña `demo`); clave RSA generada al arrancar cada API, sin JWKS ni rotación | Alcance de la PoC; se conservan firma RS256, `exp`, `iss` y `aud` |
| Identificadores no predecibles (UUID) | Ids secuenciales | A propósito, para demostrar la enumeración; la defensa es la autorización |
| Límite de tasa y revocación de tokens (STRIDE) | No implementados | Riesgo residual declarado |
| — | `POST /reset` sin autenticación, solo con `ALLOW_RESET=1` | Necesario para la demo y las mediciones; no usar fuera de 127.0.0.1 |
| — | Listados (`/me`) filtrados por dueño en los tres modos | El experimento se centra en el acceso por id |
| — | 405 antes de validar el token para métodos inexistentes | Comportamiento de FastAPI; esos casos se excluyen de E y L |
| Tabla 15: Anderson escribe el Rego | Carlos: API, OPA, frontend y mediciones; Anderson: Π\*, métricas, IA y documentos | Para que Π\* sea independiente de la política |

## Uso de IA

- **Como componente:** Isolation Forest analiza los registros de decisiones y genera alertas y recomendaciones. No interviene en el PEP ni cambia políticas; las decisiones de acceso son siempre de OPA.
- **Como apoyo al desarrollo:** el equipo usó asistentes de IA generativa (Claude, entre otros) para escribir código, documentación y análisis. Los commits con apoyo llevan la línea `Co-Authored-By`. Las decisiones de diseño, la revisión de cada resultado y la sustentación son de los integrantes.
