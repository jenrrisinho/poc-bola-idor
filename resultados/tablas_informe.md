# Resultados de validación

**Origen:** CSV suministrado — verificar procedencia

SHA-256 CSV etiquetado: `c9d213cd1ad4e118d9c93cad41316a467739b8c36e383b79ebcfe9a2a646e94f`

| Indicador | none | rbac | hybrid |
|---|---:|---:|---:|
| total_csv | 9600 | 9600 | 9600 |
| elegibles | 6387 | 6387 | 6387 |
| excluidos | 3213 | 3213 | 3213 |
| LP | 605 | 605 | 605 |
| LD | 0 | 0 | 0 |
| NP | 5782 | 4999 | 0 |
| ND | 0 | 783 | 5782 |
| n_no_autorizadas | 5782 | 5782 | 5782 |
| n_legitimas | 605 | 605 | 605 |
| distintas_no_autorizadas | 5782 | 5782 | 5782 |
| distintas_legitimas | 605 | 605 | 605 |
| E | 0.000000 | 0.135420 | 1.000000 |
| L | 1.000000 | 1.000000 | 1.000000 |
| FAR | 1.000000 | 0.864580 | 0.000000 |
| FRR | 0.000000 | 0.000000 | 0.000000 |
| BA | 0.500000 | 0.567710 | 1.000000 |
| J | 0.000000 | 0.135420 | 1.000000 |
| F1 | 0.000000 | 0.238538 | 1.000000 |
| Wilson_E | [0.000000, 0.000664] | [0.126842, 0.144482] | [0.999336, 1.000000] |
| Wilson_L | [0.993691, 1.000000] | [0.993691, 1.000000] | [0.993691, 1.000000] |
| 405_total | 2807 | 2807 | 2807 |
| 503_total | 0 | 0 | 0 |
| token_invalidos | 300 | 300 | 300 |
| token_invalidos_no_401 | 0 | 0 | 0 |
| id_inexistente | 300 | 300 | 300 |
| id_inexistente_no_404 | 0 | 0 | 0 |
| otros_http_muestra | 0 | 0 | 0 |
| p95_total_ms | 25.809850 | 39.538250 | 53.135200 |
| muestra_2995_381 | True | True | True |
| L_Wilson_ge_99 | True | True | True |
| E_Wilson_ge_99_9 | False | False | True |

## McNemar (bloqueos de Q−, solicitudes no autorizadas)

### none_vs_hybrid

- p_asintotico_texto: 10^(-1257.090)
- log10_p_asintotico: -1257.090189
- log10_p_exacto_extremo: -1740.254405
- poblacion: Q- (no autorizadas)
- estado: OK
- n_pares: 5782
- sin_par: 0
- pares_excluidos: 2613
- n00: 0
- n01: 5782
- n10: 0
- n11: 0
- chi2_continuidad: 5780.000173
- p_asintotico: N/D
- p_exacto: N/D
- metodo_preferido: asintotico
- mejora_neta: 5782

### rbac_vs_hybrid

- p_asintotico_texto: 10^(-1087.032)
- log10_p_asintotico: -1087.032308
- log10_p_exacto_extremo: -1504.547918
- poblacion: Q- (no autorizadas)
- estado: OK
- n_pares: 5782
- sin_par: 0
- pares_excluidos: 2613
- n00: 0
- n01: 4999
- n10: 0
- n11: 783
- chi2_continuidad: 4997.000200
- p_asintotico: N/D
- p_exacto: N/D
- metodo_preferido: asintotico
- mejora_neta: 4999

ΔP95 total (hybrid − none): 27.325350 ms.

## Detección de anomalías
Origen: Registros suministrados
Entrenamiento: 56; evaluación: 65; alertas: 49.
- TP: 46
- FP: 3
- TN: 13
- FN: 3
- precision: 0.938776
- recall: 0.938776
- F1: 0.938776
- FPR: 0.187500
