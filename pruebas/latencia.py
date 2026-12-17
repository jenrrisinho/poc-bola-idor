"""ΔT: latencia de GET legítimos repetidos (ana sobre sus propios recursos) en none, rbac y hybrid.

Uso, en WSL desde T2/poc con docker compose levantado (solo biblioteca estándar):
    python3 pruebas/latencia.py --n 2000 --calentamiento 200

Los modos se alternan en cada vuelta, en orden aleatorio con semilla fija, para que una
variación de la carga de la máquina afecte a los tres por igual.
Escribe resultados/latencia.csv (modo, i, ruta, obtenido, latencia_ms) y resultados/latencia_resumen.txt.
"""
import argparse
import csv
import random
import statistics
from pathlib import Path

from cliente import PUERTOS, login, pedir, reset

POC = Path(__file__).resolve().parent.parent
# Recursos de ana en los datos iniciales: documentos 1, 3 y 4; cuentas 1 y 4; movimientos 1 y 2.
RUTAS = ["/documentos/1", "/documentos/3", "/documentos/4", "/cuentas/1", "/cuentas/4",
         "/movimientos/1", "/movimientos/2"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000, help="solicitudes medidas por modo")
    ap.add_argument("--calentamiento", type=int, default=200, help="solicitudes previas, no se guardan")
    ap.add_argument("--semilla", type=int, default=2026)
    args = ap.parse_args()

    rng = random.Random(args.semilla)
    reset(PUERTOS["hybrid"])
    tokens = {modo: login(p, "ana") for modo, p in PUERTOS.items()}
    for modo, p in PUERTOS.items():
        for i in range(args.calentamiento):
            pedir(p, "GET", RUTAS[i % len(RUTAS)], tokens[modo])

    filas = []
    for i in range(args.n):
        orden = list(PUERTOS)
        rng.shuffle(orden)
        ruta = RUTAS[i % len(RUTAS)]
        for modo in orden:
            codigo, ms, _ = pedir(PUERTOS[modo], "GET", ruta, tokens[modo])
            filas.append((modo, i, ruta, codigo, ms))

    carpeta = POC / "resultados"
    carpeta.mkdir(exist_ok=True)
    with open(carpeta / "latencia.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["modo", "i", "ruta", "obtenido", "latencia_ms"])
        for modo, i, ruta, codigo, ms in filas:
            w.writerow([modo, i, ruta, codigo, f"{ms:.3f}"])

    lineas = [f"n={args.n} por modo, calentamiento={args.calentamiento}, semilla={args.semilla}",
              "Latencia del cliente en ms (percentiles con statistics.quantiles, método inclusive)",
              f"{'modo':7} {'n':>5} {'n_200':>6} {'media':>7} {'P50':>7} {'P95':>7} {'P99':>7}"]
    p95 = {}
    for modo in PUERTOS:
        datos = [ms for m, _, _, _, ms in filas if m == modo]
        ok = sum(1 for m, _, _, c, _ in filas if m == modo and c == 200)
        q = statistics.quantiles(datos, n=100, method="inclusive")
        p95[modo] = q[94]
        lineas.append(f"{modo:7} {len(datos):>5} {ok:>6} {statistics.mean(datos):7.2f} "
                      f"{q[49]:7.2f} {q[94]:7.2f} {q[98]:7.2f}")
    lineas += [f"ΔT (P95 rbac − P95 none)   = {p95['rbac'] - p95['none']:.2f} ms",
               f"ΔT (P95 hybrid − P95 none) = {p95['hybrid'] - p95['none']:.2f} ms",
               f"ΔT (P95 hybrid − P95 rbac) = {p95['hybrid'] - p95['rbac']:.2f} ms"]
    texto = "\n".join(lineas) + "\n"
    (carpeta / "latencia_resumen.txt").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
