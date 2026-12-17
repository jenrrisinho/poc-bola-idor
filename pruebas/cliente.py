"""Funciones HTTP comunes de medir.py y latencia.py. Solo biblioteca estándar.

Usa una conexión persistente (keep-alive) por puerto, igual para los tres modos.
"""
import http.client
import json
import time

PUERTOS = {"none": 8001, "rbac": 8002, "hybrid": 8003}
HOST = "127.0.0.1"
_conexiones = {}


def pedir(puerto, metodo, ruta, token=None, cuerpo=None):
    """Envía una solicitud y devuelve (código HTTP, latencia en ms, cuerpo en bytes)."""
    cabeceras = {}
    if token is not None:
        cabeceras["Authorization"] = f"Bearer {token}"
    datos = None
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode()
        cabeceras["Content-Type"] = "application/json"
    for intento in (1, 2):  # si la conexión se cerró, se abre otra y se reintenta una vez
        con = _conexiones.get(puerto) or http.client.HTTPConnection(HOST, puerto, timeout=10)
        _conexiones[puerto] = con
        try:
            t0 = time.perf_counter()
            con.request(metodo, ruta, body=datos, headers=cabeceras)
            r = con.getresponse()
            contenido = r.read()
            ms = (time.perf_counter() - t0) * 1000
            return r.status, ms, contenido
        except (http.client.HTTPException, OSError):
            con.close()
            _conexiones.pop(puerto, None)
            if intento == 2:
                raise


def login(puerto, usuario):
    codigo, _, contenido = pedir(puerto, "POST", "/login", cuerpo={"sub": usuario, "password": "demo"})
    if codigo != 200:
        raise SystemExit(f"login de {usuario} en {puerto} devolvió {codigo}")
    return json.loads(contenido)["token"]


def reset(puerto):
    codigo, _, _ = pedir(puerto, "POST", "/reset")
    if codigo != 200:
        raise SystemExit(f"/reset en {puerto} devolvió {codigo}")
