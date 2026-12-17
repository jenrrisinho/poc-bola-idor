# CBS07 – T2: validación independiente de la autorización contextual

Parte de análisis y documentación de Anderson, integrada en el repositorio de la PoC. No consultó `opa/policy.rego` ni `app.py`: trabaja solo con `docs/REGLAS.md`, `db/init.sql` y los archivos de `resultados/` que produce la PoC. El informe y el T1 corregido se entregan aparte (Word).

## Reproducir en Windows, Linux o macOS

Desde la carpeta raíz de este paquete, con Python 3.11–3.13 y dependencias compatibles:

```bash
python -m venv .venv
# PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-validacion.txt
python scripts/reproducir.py
python -m pytest -q pruebas/test_validacion.py pruebas/test_datos_reales.py
```

El primer script convierte de manera explícita el PostgreSQL del `db/init.sql` entregado a SQLite en memoria (series, arrays, SERIAL, fecha y vistas). Valida el SHA-256 del archivo y comprueba cardinalidades y referencias. No ejecuta SQL contra una BD activa ni consulta Rego. Si cambia `init.sql`, revisar la traducción o exportar el snapshot desde una BD desechable de PostgreSQL y usar el JSON normalizado con `pi_estrella.py`.

## Entradas y salidas

- `db/init.sql` y `docs/REGLAS.md`: única fuente de la decisión esperada Π*. `REGLAS.md` incluye la tercera organización (`centro`), que agrega `init.sql` sin alterar P6. La asignación de tareas se aclara en la Tabla 15 del T1.
- `docs/pi_manual_30.csv`: 30 casos razonados manualmente (12 permitidos y 18 denegados), verificados con el oráculo. Los primeros 18 conservan 7 permitidos/11 denegados del T1. No se afirma que los 30 se hayan ejecutado todos en la API.
- `resultados/medicion.csv`: original de 28 800 filas; `medicion_etiquetada.csv` añade esperado y regla sin cambiar columnas originales. `pi_estrella.csv` tiene 6387 casos únicos con acciones disponibles. `datos_normalizados.json` es derivado únicamente del SQL.
- `resultados/validacion/metricas.json`, `metricas.csv`, `exclusiones.csv`, `decisiones_incorrectas.csv`, `desglose_reglas.csv` y `comparacion.png`: resultados calculados. `auditoria.json` registra hashes, población, estratos, comprobación de 405, cobertura y latencia. `latencia_recalculada.csv` proviene de la prueba de rendimiento separada. `tablas_informe.md` resume el análisis.
- `docs/registros/`: trazas originales y descripción de ataques. `resultados/ia/`: conjuntos de entrenamiento/evaluación, verdad de referencia, alertas y resultados por modo; `resumen_tres_modos.json` compara los tres modelos entrenados por separado.
- `ejemplo_sintetico/`: únicamente regresión de software, NO evidencia de la PoC.

## Interpretación y controles de calidad

Cada modo tiene 9600 solicitudes, 9000 de grupo muestra, 300 de ID inexistente y 300 de token inválido. De muestra, 2613 son 405; quedan 6387 elegibles (5782 no autorizadas y 605 legítimas distintas). Los 2807 códigos 405 totales incluyen 95 de ID inexistente y 99 de token inválido; no sumar estos dos grupos otra vez. Los 205 ID inexistentes con acción disponible retornan 404 y los 201 tokens inválidos con acción disponible retornan 401. No hay 503 ni otros códigos. Se comprueba que 405 coincide exactamente con acciones no disponibles. Para E/L solo entran 200, 403, 404 de muestra; 503 se reporta aparte, con sensibilidad como denegación si aparece.

La muestra está estratificada (según compañero, hasta la mitad elegida entre propietario/ticket); en los datos se observa 1548/9000 (17,20 %) de dueño o ticket abierto y 1091/6387 (17,08 %) en elegibles. No son necesariamente legítimas por P4–P6. Hay claves únicas idénticas por modo. McNemar usa Q− y compara none/hybrid y rbac/hybrid. Los p-valores son menores que la precisión numérica de float: se guardan como null con log10 y representación textual; no se interpreta p=0. Wilson al 95 % es bilateral; la cota exacta unilateral FAR para cero fallos es distinta. No extrapolar a producción sin justificar independencia/representatividad. E ponderada y X requieren pesos, no suministrados.

Cauth estática 6/6 y prueba dinámica de autenticación 36/36 se verifican contra el reporte `cobertura.txt`, no mediante inspección directa del código de la API. La prueba de latencia usa `latencia.csv` (2000 solicitudes 200 por modo, calentamiento reportado de 200), P95 19,31215 / 19,161 / 28,5388 ms, diferencia hybrid–none +9,22665 ms. No confundir con P95 de toda la mezcla de `medicion.csv`.

## IA y limitaciones

Cada traza tiene 126 eventos de la población pequeña original; no se reetiqueta con la población ampliada. Primeras cuatro rondas (56 eventos) para entrenamiento, quinta ronda más dos escrituras normales (16), y 49 eventos de ataques autenticados para evaluación. Cinco eventos 401 sin identidad se reportan por separado, no se pasan a Isolation Forest. Las etiquetas salen del guion de REGISTRO_EJEMPLO.md contrastado con la secuencia, no de `allow`/`reasons`. Se preserva historial causal de 60 s entre entrenamiento y evaluación, sin usar observaciones futuras. 200 árboles, contaminación 0,05, semilla 42. Los resultados por modo son 46 TP, 3 FP, 13 TN, 3 FN. Los tres FN son Fabio suspendido; las tres FP son lecturas normales con ticket de Carla. Es una evaluación exploratoria de una traza corta y repetitiva, no un rendimiento garantizado. La regla P4 bloquea los intentos de Fabio en hybrid pese al fallo de la IA. Durante la enumeración de Diego hay dos lecturas propias legítimas con 200: la detección de comportamiento no equivale a autorizar o denegar. El detector no interviene en el PEP. La descripción de ejemplo dice “se bloquean todos los ataques”; se precisa: todos los accesos autenticados no autorizados a objetos existentes de esa secuencia, no todos los eventos de ataque.

## Integración y sustentación

Entregar el T1 corregido, el informe aplicativo, matrices, scripts, resultados y pruebas. El compañero conserva API/OPA/frontend y debe incorporar las evidencias de Break & Repair, configuración del despliegue, commit y video; estos no se infieren de los CSV. Verificar ambos autores las conclusiones y documentar el apoyo de IA. Mostrar en video una lectura y escritura ajena, P6 con ticket, Fabio suspendido, métricas (denominadores y exclusiones), Wilson/McNemar, latencia separada y alerta de IA con falso negativo. No subir contraseñas ni tokens; los datos de negocio son ficticios. No usar resultados sintéticos como resultados de la PoC.
