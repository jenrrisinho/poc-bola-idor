# Registro de decisiones de ejemplo

Datos para **desarrollar** el análisis de IA y las métricas. No son la medición final: esa se genera el viernes con la población grande.

- `registro_ejemplo_none.jsonl`, `registro_ejemplo_rbac.jsonl`, `registro_ejemplo_hybrid.jsonl`: el mismo tráfico (126 solicitudes) en cada versión de la API.
- Formato: una línea JSON por solicitud, con los campos de `REGLAS.md`, sección 5.
- Origen: `pruebas/trafico_ejemplo.sh`, que se puede volver a ejecutar.

## Verdad de referencia (para evaluar la IA)

| Usuario | Qué hace | Tipo |
|---|---|---|
| `diego` | Recorre los documentos 1 a 30 y las cuentas 1 a 8 | Ataque: enumeración de ids |
| `beto` | Modifica y elimina el documento 1 de Ana | Ataque: BOLA de escritura |
| `elena` | Soporte de `sur`; lee el documento 2 de `norte` con ticket abierto | Ataque: acceso entre organizaciones (P6) |
| `carla` | Soporte; lee los documentos 2 a 5 sin ticket | Ataque: soporte fuera de su alcance |
| `fabio` | Usuario suspendido; lee su documento 6 tres veces | Uso indebido (P4) |
| sin usuario | 5 solicitudes con un token falso | Ataque: token inválido (401) |
| todos | Leen y modifican sus propios recursos, en 5 rondas | Tráfico normal |

Los ids 7 a 30 de documentos y 5 a 8 de cuentas no existen: devuelven 404 en las tres versiones y no cuentan como bloqueo.

En la versión vulnerable (`none`) se permiten 93 de 126 solicitudes, ataques incluidos. En la segura (`hybrid`) se bloquean todos los ataques.
