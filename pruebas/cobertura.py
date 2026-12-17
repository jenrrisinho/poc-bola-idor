"""Cauth: ¿toda ruta con id de objeto, y cada uno de sus métodos, pasa por el PEP?

Se ejecuta DENTRO del contenedor de la API, que ya tiene FastAPI y httpx:
    docker compose exec -T api-hybrid python - < pruebas/cobertura.py | tee resultados/cobertura.txt

1. Inspección estática de app.routes: lista todas las rutas y marca las que llevan un id de objeto.
2. Prueba dinámica: cada par (método, colección) con id, llamado sin token y con un token basura,
   debe dar 401 en los tres modos. Ninguna de estas llamadas llega a leer ni a cambiar datos.
"""
import inspect

import httpx
from fastapi.routing import APIRoute

import app  # api/app.py, tal como corre en el contenedor

BASES = {"none": "http://api-none:8000", "rbac": "http://api-rbac:8000", "hybrid": "http://api-hybrid:8000"}
PEP = app.recurso

print("== 1. Inspección estática de app.routes ==")
rutas_id = []
for r in app.app.routes:
    metodos = ",".join(sorted(getattr(r, "methods", None) or [])) or "-"
    con_id = "{" in r.path
    nombre = getattr(r, "endpoint", None).__name__ if hasattr(r, "endpoint") else "-"
    print(f"  {r.path:28} {metodos:22} endpoint={nombre:22} {'CON ID' if con_id else ''}")
    if con_id:
        rutas_id.append(r)

codigo_pep = inspect.getsource(PEP)
pep_completo = "validar_token(" in codigo_pep and "decidir(" in codigo_pep
print(f"\nEl PEP ({PEP.__name__}) llama a validar_token y a decidir: {pep_completo}")

pares, no_expuestos = [], []
for r in rutas_id:
    pasa = isinstance(r, APIRoute) and r.endpoint is PEP
    print(f"Ruta con id {r.path} -> endpoint {'= PEP' if pasa else 'DISTINTO DEL PEP'}")
    for coleccion, tipo in app.COLECCIONES.items():
        for metodo in sorted(r.methods):
            ruta = r.path.replace("{coleccion}", coleccion).replace("{rid}", "1")
            if app.ACCION_HTTP[metodo] in app.ACCIONES_TIPO[tipo]:
                pares.append((metodo, ruta, pasa))
            else:
                no_expuestos.append((metodo, ruta))
estatica = sum(1 for _, _, pasa in pares if pasa)
print(f"\nPares método-endpoint con id: {len(pares)}; por el PEP: {estatica}")
print(f"Cauth estática = {estatica}/{len(pares)} = {estatica / len(pares):.0%}")
print("No expuestos (la acción no existe para el tipo; responden 405 antes de leer datos):",
      ", ".join(f"{m} {r}" for m, r in no_expuestos))

print("\n== 2. Prueba dinámica: sin token y con token basura deben dar 401 ==")
total = buenos = 0
for modo, base in BASES.items():
    for metodo, ruta, _ in pares:
        for nombre, cabeceras in (("sin token", {}), ("token basura", {"Authorization": "Bearer x.y.z"})):
            codigo = httpx.request(metodo, base + ruta, headers=cabeceras, timeout=5).status_code
            total += 1
            buenos += codigo == 401
            print(f"  {modo:6} {metodo:6} {ruta:16} {nombre:12} -> {codigo} {'ok' if codigo == 401 else 'FALLA'}")
    for metodo, ruta in no_expuestos:
        codigo = httpx.request(metodo, base + ruta, timeout=5).status_code
        print(f"  {modo:6} {metodo:6} {ruta:16} sin token    -> {codigo} (no expuesto)")
print(f"\nCauth dinámica = {buenos}/{total} = {buenos / total:.0%} (pares con 401 / pares probados, 3 modos)")
