"""PoC de BOLA/IDOR: API REST de una plataforma financiera FICTICIA.

AUTHZ_MODE elige el control de acceso (lo único que cambia entre versiones):
  none   -> solo autenticación. VULNERABLE A PROPÓSITO: es la línea base.
  rbac   -> autenticación y rol (RBAC puro, Teorema 1 del T1).
  hybrid -> L0 a L4: el PEP consulta a OPA (PDP) con atributos de la BD (PIP).
Solo para uso local (127.0.0.1) con datos ficticios.
"""
import hmac
import json
import os
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import jwt
import psycopg
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Body, FastAPI, Header, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from psycopg import sql
from psycopg.rows import dict_row
from pydantic import BaseModel

MODE = os.environ.get("AUTHZ_MODE", "hybrid")
if MODE not in ("none", "rbac", "hybrid"):
    raise SystemExit(f"AUTHZ_MODE inválido: {MODE}")
DATABASE_URL = os.environ["DATABASE_URL"]
OPA_URL = os.environ.get("OPA_URL", "http://opa:8181/v1/data/authz/decision")
LOG_FILE = os.environ.get("LOG_FILE", "/logs/decisiones.jsonl")
DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD", "demo")  # IdP simulado: misma clave para todos
ALLOW_RESET = os.environ.get("ALLOW_RESET") == "1"
ISS, AUD = "poc-idp", "poc-api"

# Par de claves RS256 creado al arrancar: los tokens caducan al reiniciar.
PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_KEY = PRIVATE_KEY.public_key()

COLECCIONES = {"documentos": "documento", "cuentas": "cuenta", "movimientos": "movimiento"}
ACCION_HTTP = {"GET": "leer", "PATCH": "modificar", "DELETE": "eliminar"}
ACCIONES_TIPO = {
    "documento": {"leer", "modificar", "eliminar"},
    "cuenta": {"leer", "modificar"},
    "movimiento": {"leer"},
}
EDITABLES = {"documento": {"titulo", "contenido"}, "cuenta": {"alias"}}
# R1: igual que `pa` en opa/policy.rego; aquí lo usa solo el modo rbac.
PA = {
    "cliente": ACCIONES_TIPO,
    "soporte": {"documento": {"leer"}, "cuenta": {"leer"}, "movimiento": {"leer"}},
}
# PIP: atributos del recurso leídos de la BD, nunca de la petición.
SQL_RECURSO = {
    "documento": "SELECT id, owner, org, status, titulo, contenido FROM documentos WHERE id = %s",
    "cuenta": "SELECT id, owner, org, status, alias, saldo FROM cuentas WHERE id = %s",
    "movimiento": """SELECT m.id, c.owner, c.org, NULL AS status, m.cuenta_id, m.fecha, m.descripcion, m.monto
                     FROM movimientos m JOIN cuentas c ON c.id = m.cuenta_id WHERE m.id = %s""",
}

app = FastAPI(title=f"PoC BOLA/IDOR (modo {MODE})")
# CORS solo para el frontend de demostración: la página de un puerto compara los tres.
# Lista explícita de orígenes locales (nunca "*").
ORIGENES_DEMO = [f"http://{h}:{p}" for h in ("localhost", "127.0.0.1") for p in (8001, 8002, 8003)]
app.add_middleware(CORSMiddleware, allow_origins=ORIGENES_DEMO, allow_methods=["GET", "POST", "PATCH", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])
_log_lock = threading.Lock()


def conectar():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def registrar(entrada: dict) -> None:
    """Una línea JSON por solicitud (formato en T2/REGLAS.md, sección 5)."""
    with _log_lock, open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False, default=str) + "\n")


def validar_token(authorization: str | None) -> dict:
    """L0: firma RS256, expiración, emisor y audiencia."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "falta el token")
    try:
        return jwt.decode(authorization[7:], PUBLIC_KEY, algorithms=["RS256"], audience=AUD,
                          issuer=ISS, options={"require": ["exp", "sub", "iss", "aud"]})
    except jwt.PyJWTError:
        raise HTTPException(401, "token inválido")


def ticket_abierto(con, soporte: str, tipo: str, fila: dict) -> bool:
    # Para un movimiento cuenta el ticket sobre su cuenta.
    tipo_t, id_t = ("cuenta", fila["cuenta_id"]) if tipo == "movimiento" else (tipo, fila["id"])
    q = "SELECT 1 FROM tickets WHERE soporte = %s AND tipo = %s AND recurso_id = %s AND estado = 'abierto'"
    return con.execute(q, (soporte, tipo_t, id_t)).fetchone() is not None


def decidir(usuario: dict, roles: list, accion: str, recurso: dict | None, ticket: bool):
    """Devuelve (allow, reasons). allow = None significa error del PDP (L4: se deniega)."""
    if recurso is None:
        return False, ["no_existe"]
    if MODE == "none":
        return True, ["solo_auth"]  # VULNERABLE A PROPÓSITO: no verifica nada del objeto
    if MODE == "rbac":
        ok = any(accion in PA.get(rol, {}).get(recurso["type"], set()) for rol in roles)
        return ok, ["R1_ok" if ok else "R1"]
    entrada = {"user": {"sub": usuario["sub"], "roles": roles, "org": usuario["org"], "status": usuario["status"]},
               "action": accion, "resource": recurso, "ticket_open": ticket}
    try:
        r = httpx.post(OPA_URL, json={"input": entrada}, timeout=1.0)
        r.raise_for_status()
        resultado = r.json().get("result") or {}
    except (httpx.HTTPError, ValueError):
        return None, ["error_pdp"]
    if resultado.get("allow") is not True:  # cualquier respuesta rara se trata como denegación
        return False, resultado.get("reasons", ["sin_resultado"])
    return True, resultado.get("reasons", [])


class Credenciales(BaseModel):
    sub: str
    password: str


@app.get("/", include_in_schema=False)
def inicio():
    """Frontend de demostración Break & Repair (HTML y JS plano)."""
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.post("/login")
def login(datos: Credenciales):
    """IdP simulado (fuera del alcance): emite un JWT RS256 de 30 minutos."""
    with conectar() as con:
        u = con.execute("SELECT sub, rol FROM usuarios WHERE sub = %s", (datos.sub,)).fetchone()
    if u is None or not hmac.compare_digest(datos.password.encode(), DEMO_PASSWORD.encode()):
        raise HTTPException(401, "credenciales inválidas")
    ahora = datetime.now(timezone.utc)
    claims = {"sub": u["sub"], "roles": [u["rol"]], "iss": ISS, "aud": AUD,
              "iat": ahora, "exp": ahora + timedelta(minutes=30)}
    return {"token": jwt.encode(claims, PRIVATE_KEY, algorithm="RS256"), "modo": MODE}


@app.get("/me")
def me(authorization: str | None = Header(None)):
    claims = validar_token(authorization)
    with conectar() as con:
        u = con.execute("SELECT sub, nombre, rol, org, status FROM usuarios WHERE sub = %s",
                        (claims["sub"],)).fetchone()
        docs = con.execute("SELECT id, titulo, status FROM documentos WHERE owner = %s ORDER BY id",
                           (claims["sub"],)).fetchall()
        cuentas = con.execute("SELECT id, alias, status FROM cuentas WHERE owner = %s ORDER BY id",
                              (claims["sub"],)).fetchall()
    # El listado se filtra por dueño en todos los modos: el experimento se centra en el acceso por id.
    return jsonable_encoder({"usuario": u, "modo": MODE, "documentos": docs, "cuentas": cuentas})


@app.post("/reset")
def reset():
    """Restaura los datos ficticios (para repetir pruebas). Solo si ALLOW_RESET=1."""
    if not ALLOW_RESET:
        raise HTTPException(404)
    with conectar() as con:
        con.execute(Path("/db/init.sql").read_text(encoding="utf-8"))
    return {"ok": True}


# PEP: TODA ruta con id de objeto pasa por esta única función (mediación completa, Cauth).
@app.api_route("/{coleccion}/{rid}", methods=["GET", "PATCH", "DELETE"])
def recurso(coleccion: str, rid: int, request: Request,
            cambios: dict | None = Body(None), authorization: str | None = Header(None)):
    t0 = time.perf_counter()
    tipo = COLECCIONES.get(coleccion)
    accion = ACCION_HTTP[request.method]
    if tipo is None:
        raise HTTPException(404)
    if accion not in ACCIONES_TIPO[tipo]:
        raise HTTPException(405)
    reg = {"ts": datetime.now(timezone.utc).isoformat(), "request_id": str(uuid.uuid4()), "mode": MODE,
           "method": request.method, "path": request.url.path, "action": accion,
           "resource_type": tipo, "resource_id": rid}
    try:
        claims = validar_token(authorization)  # L0
    except HTTPException:
        registrar(reg | {"allow": False, "reasons": ["token_invalido"], "http_status": 401,
                         "latency_ms": round((time.perf_counter() - t0) * 1000, 2)})
        raise

    cuerpo = None
    with conectar() as con:
        usuario = con.execute("SELECT sub, org, status FROM usuarios WHERE sub = %s",
                              (claims["sub"],)).fetchone()
        if usuario is None:
            raise HTTPException(401, "usuario desconocido")
        roles = claims.get("roles", [])
        fila = con.execute(SQL_RECURSO[tipo], (rid,)).fetchone()  # PIP
        atributos = None if fila is None else {"type": tipo, "id": rid, "owner": fila["owner"],
                                               "org": fila["org"], "status": fila["status"]}
        ticket = fila is not None and ticket_abierto(con, usuario["sub"], tipo, fila)
        allow, reasons = decidir(usuario, roles, accion, atributos, ticket)

        if allow is None:
            codigo, cuerpo = 503, {"detail": "servicio de autorización no disponible"}
        elif not allow:
            es_dueno = atributos is not None and atributos["owner"] == usuario["sub"]
            codigo = 403 if es_dueno else 404  # 404: no revela que el objeto existe
            cuerpo = {"detail": "prohibido" if es_dueno else "no encontrado"}
        elif accion == "leer":
            codigo, cuerpo = 200, fila
        elif accion == "modificar":
            campos = {k: v for k, v in (cambios or {}).items() if k in EDITABLES[tipo]}
            if not campos:
                codigo, cuerpo = 400, {"detail": f"campos editables: {sorted(EDITABLES[tipo])}"}
            else:
                asignaciones = sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(k)) for k in campos)
                con.execute(sql.SQL("UPDATE {} SET {} WHERE id = %s").format(sql.Identifier(coleccion), asignaciones),
                            [*campos.values(), rid])
                codigo, cuerpo = 200, {"actualizado": rid, "campos": sorted(campos)}
        else:
            con.execute(sql.SQL("DELETE FROM {} WHERE id = %s").format(sql.Identifier(coleccion)), (rid,))
            codigo, cuerpo = 200, {"eliminado": rid}

    a = atributos or {}
    registrar(reg | {"sub": usuario["sub"], "roles": roles, "user_org": usuario["org"],
                     "user_status": usuario["status"], "owner": a.get("owner"), "resource_org": a.get("org"),
                     "resource_status": a.get("status"), "ticket_open": ticket, "allow": bool(allow),
                     "reasons": reasons, "http_status": codigo,
                     "latency_ms": round((time.perf_counter() - t0) * 1000, 2)})
    return JSONResponse(status_code=codigo, content=jsonable_encoder(cuerpo))
