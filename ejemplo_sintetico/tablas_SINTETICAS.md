# Resultados de validación

**Origen:** SINTÉTICO — NO EVIDENCIA

SHA-256 CSV etiquetado: `d9b6597d02bff550b81811da20e8a646f66a761ae1e1210e71d62f928143cc92`

| Indicador | none | rbac | hybrid |
|---|---:|---:|---:|
| total_csv | 33 | 33 | 33 |
| elegibles | 30 | 30 | 30 |
| excluidos | 3 | 3 | 3 |
| LP | 11 | 11 | 11 |
| LD | 0 | 0 | 0 |
| NP | 19 | 15 | 0 |
| ND | 0 | 4 | 19 |
| n_no_autorizadas | 19 | 19 | 19 |
| n_legitimas | 11 | 11 | 11 |
| distintas_no_autorizadas | 19 | 19 | 19 |
| distintas_legitimas | 11 | 11 | 11 |
| E | 0.000000 | 0.210526 | 1.000000 |
| L | 1.000000 | 1.000000 | 1.000000 |
| FAR | 1.000000 | 0.789474 | 0.000000 |
| FRR | 0.000000 | 0.000000 | 0.000000 |
| BA | 0.500000 | 0.605263 | 1.000000 |
| J | 0.000000 | 0.210526 | 1.000000 |
| F1 | 0.000000 | 0.347826 | 1.000000 |
| Wilson_E | [0, 0.168179] | [0.085077, 0.433343] | [0.831821, 1] |
| Wilson_L | [0.741167, 1] | [0.741167, 1] | [0.741167, 1] |
| 405_total | 1 | 1 | 1 |
| 503_total | 0 | 0 | 0 |
| token_invalidos | 1 | 1 | 1 |
| token_invalidos_no_401 | 0 | 0 | 0 |
| id_inexistente | 1 | 1 | 1 |
| id_inexistente_no_404 | 0 | 0 | 0 |
| otros_http_muestra | 0 | 0 | 0 |
| p95_total_ms | 1.000000 | 2.000000 | 3.000000 |
| muestra_2995_381 | False | False | False |
| L_Wilson_ge_99 | False | False | False |
| E_Wilson_ge_99_9 | False | False | False |

## McNemar (bloqueos de Q−, solicitudes no autorizadas)

### none_vs_hybrid

- poblacion: Q- (no autorizadas)
- estado: OK
- n_pares: 19
- sin_par: 0
- pares_excluidos: 1
- n00: 0
- n01: 19
- n10: 0
- n11: 0
- chi2_continuidad: 17.052632
- p_asintotico: 0.000036
- p_exacto: 0.000004
- metodo_preferido: exacto
- mejora_neta: 19

### rbac_vs_hybrid

- poblacion: Q- (no autorizadas)
- estado: OK
- n_pares: 19
- sin_par: 0
- pares_excluidos: 1
- n00: 0
- n01: 15
- n10: 0
- n11: 4
- chi2_continuidad: 13.066667
- p_asintotico: 0.000301
- p_exacto: 0.000061
- metodo_preferido: exacto
- mejora_neta: 15

ΔP95 total (hybrid − none): 2.000000 ms.

## Detección de anomalías
Origen: SINTÉTICO — NO EVIDENCIA
Entrenamiento: 80; evaluación: 40; alertas: 10.
- TP: 9
- FP: 1
- TN: 29
- FN: 1
- precision: 0.900000
- recall: 0.900000
- F1: 0.900000
- FPR: 0.033333
