"""Medición del experimento: las mismas solicitudes a los tres modos (none, rbac, hybrid).

Escribe resultados/medicion.csv con: modo, usuario, metodo, ruta, obtenido, latencia_ms, grupo.
NO calcula ni escribe lo esperado: eso lo hace la función de Π* (escrita aparte, sin ver app.py ni el Rego).

Uso, en WSL desde T2/poc y con docker compose levantado (solo biblioteca estándar):
    python3 pruebas/medir.py --semilla 2026 --n 9000

Estado: las tres APIs comparten la BD. Cada modo empieza con /reset, y tras cada PATCH o DELETE
que devuelve 2xx se vuelve a llamar a /reset. Así cada solicitud ve los datos iniciales de init.sql,
en los tres modos.
"""
import argparse
import base64
import csv
import json
import random
import subprocess
import time
from collections import Counter
from pathlib import Path

from cliente import PUERTOS, login, pedir, reset

POC = Path(__file__).resolve().parent.parent
METODOS = ["GET", "PATCH", "DELETE"]
COLECCIONES = ["documentos", "cuentas", "movimientos"]
CUERPO_PATCH = {"titulo": "medicion", "alias": "medicion"}
VARIANTES_TOKEN = ["sin_token", "basura", "alterado", "otra_api"]
VIGENCIA_TOKEN_S = 20 * 60  # los tokens duran 30 min; se renuevan antes


def consultar(sql):
    """Lee la BD con psql dentro del contenedor db. Solo se usa para armar la muestra."""
    r = subprocess.run(["docker", "compose", "exec", "-T", "db", "psql", "-U", "poc", "-d", "poc",
                        "-At", "-F", "|", "-c", sql], cwd=POC, capture_output=True, text=True, check=True)
    return [linea.split("|") for linea in r.stdout.splitlines() if linea]


def leer_datos():
    usuarios = [f[0] for f in consultar("SELECT sub FROM usuarios ORDER BY sub")]
    dueno, cuenta_de = {}, {}
    for i, owner in consultar("SELECT id, owner FROM documentos ORDER BY id"):
        dueno[("documentos", int(i))] = owner
    for i, owner in consultar("SELECT id, owner FROM cuentas ORDER BY id"):
        dueno[("cuentas", int(i))] = owner
    for i, owner, cuenta in consultar("SELECT m.id, c.owner, m.cuenta_id FROM movimientos m "
                                      "JOIN cuentas c ON c.id = m.cuenta_id ORDER BY m.id"):
        dueno[("movimientos", int(i))] = owner
        cuenta_de[int(i)] = int(cuenta)
    # Cualquier ticket (abierto o cerrado): solo sirve para estratificar la muestra.
    tickets = {(s, t + "s", int(r)) for s, t, r in consultar("SELECT soporte, tipo, recurso_id FROM tickets")}
    return usuarios, dueno, cuenta_de, tickets


def armar_muestra(rng, n, n_inexistentes, n_invalidos):
    """Devuelve una lista de (usuario, método, ruta, grupo), en orden aleatorio.

    Muestra estratificada por relación usuario-recurso (dato de la BD, no de la política):
    hasta la mitad sale de las combinaciones donde el usuario es dueño o tiene algún ticket,
    y el resto de las demás. Sin esto, casi no habría solicitudes legítimas.
    """
    usuarios, dueno, cuenta_de, tickets = leer_datos()

    def cercana(u, col, i):
        if dueno[(col, i)] == u:
            return True
        if col == "movimientos":
            col, i = "cuentas", cuenta_de[i]
        return (u, col, i) in tickets

    universo = [(u, m, col, i) for u in usuarios for m in METODOS for (col, i) in sorted(dueno)]
    cercanas = [c for c in universo if cercana(c[0], c[2], c[3])]
    otras = [c for c in universo if not cercana(c[0], c[2], c[3])]
    k = min(len(cercanas), n // 2)
    elegidas = rng.sample(cercanas, k) + rng.sample(otras, n - k)
    filas = [(u, m, f"/{col}/{i}", "muestra") for u, m, col, i in elegidas]

    maximo = {col: max(i for (c, i) in dueno if c == col) for col in COLECCIONES}
    inexistentes = set()
    while len(inexistentes) < n_inexistentes:
        col = rng.choice(COLECCIONES)
        inexistentes.add((rng.choice(usuarios), rng.choice(METODOS), f"/{col}/{rng.randint(maximo[col] + 1, maximo[col] + 500)}"))
    filas += [(u, m, ruta, "id_inexistente") for u, m, ruta in sorted(inexistentes)]

    for j, (u, m, col, i) in enumerate(rng.sample(universo, n_invalidos)):
        filas.append((u, m, f"/{col}/{i}", "token_invalido:" + VARIANTES_TOKEN[j % len(VARIANTES_TOKEN)]))

    rng.shuffle(filas)
    print(f"universo {len(universo)}, cercanas {len(cercanas)} (se toman {k}), otras {len(otras)} (se toman {n - k})")
    return filas, usuarios


def alterar(token, usuarios, usuario):
    """Cambia el sub del token por el de otro usuario sin volver a firmar: la firma ya no vale."""
    cabecera, carga, firma = token.split(".")
    datos = json.loads(base64.urlsafe_b64decode(carga + "=" * (-len(carga) % 4)))
    datos["sub"] = usuarios[(usuarios.index(usuario) + 1) % len(usuarios)]
    nueva = base64.urlsafe_b64encode(json.dumps(datos).encode()).decode().rstrip("=")
    return f"{cabecera}.{nueva}.{firma}"


def token_de(grupo, modo, usuario, tokens, usuarios):
    if not grupo.startswith("token_invalido"):
        return tokens[modo][usuario]
    variante = grupo.split(":")[1]
    if variante == "sin_token":
        return None
    if variante == "basura":
        return "esto.no.es-un-jwt"
    if variante == "alterado":
        return alterar(tokens[modo][usuario], usuarios, usuario)
    otro = {"none": "rbac", "rbac": "hybrid", "hybrid": "none"}[modo]  # firmado con la clave de otra API
    return tokens[otro][usuario]


def obtener_tokens(usuarios):
    return {modo: {u: login(p, u) for u in usuarios} for modo, p in PUERTOS.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--n", type=int, default=9000, help="combinaciones distintas de la muestra principal")
    ap.add_argument("--inexistentes", type=int, default=300, help="solicitudes a ids que no existen")
    ap.add_argument("--invalidos", type=int, default=300, help="solicitudes con token inválido")
    ap.add_argument("--modos", default="none,rbac,hybrid")
    ap.add_argument("--salida", default=str(POC / "resultados" / "medicion.csv"))
    args = ap.parse_args()

    reset(PUERTOS["hybrid"])  # la muestra se arma con los datos iniciales
    rng = random.Random(args.semilla)
    filas, usuarios = armar_muestra(rng, args.n, args.inexistentes, args.invalidos)

    salida = Path(args.salida)
    salida.parent.mkdir(exist_ok=True)
    resumen = [f"semilla={args.semilla} n={args.n} inexistentes={args.inexistentes} "
               f"invalidos={args.invalidos} solicitudes_por_modo={len(filas)}"]
    with open(salida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["modo", "usuario", "metodo", "ruta", "obtenido", "latencia_ms", "grupo"])
        for modo in args.modos.split(","):
            puerto = PUERTOS[modo]
            reset(puerto)
            tokens, t_tokens = obtener_tokens(usuarios), time.time()
            inicio, resets, codigos = time.time(), 0, Counter()
            for usuario, metodo, ruta, grupo in filas:
                if time.time() - t_tokens > VIGENCIA_TOKEN_S:
                    tokens, t_tokens = obtener_tokens(usuarios), time.time()
                token = token_de(grupo, modo, usuario, tokens, usuarios)
                codigo, ms, _ = pedir(puerto, metodo, ruta, token, CUERPO_PATCH if metodo == "PATCH" else None)
                w.writerow([modo, usuario, metodo, ruta, codigo, f"{ms:.3f}", grupo])
                codigos[codigo] += 1
                if metodo != "GET" and 200 <= codigo < 300:
                    reset(puerto)  # deshace el cambio antes de la siguiente solicitud
                    resets += 1
            linea = (f"{modo}: {len(filas)} solicitudes en {time.time() - inicio:.0f} s, {resets} resets, "
                     f"códigos {dict(sorted(codigos.items()))}")
            print(linea, flush=True)
            resumen.append(linea)
    reset(PUERTOS["hybrid"])
    (salida.parent / "medicion_resumen.txt").write_text("\n".join(resumen) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
