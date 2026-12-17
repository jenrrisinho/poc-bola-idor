#!/usr/bin/env bash
# L4 (falla segura): si OPA no responde, la versión hybrid debe denegar (503), no permitir.
# Uso: bash pruebas/falla_opa.sh   (con docker compose levantado). Guarda resultados/falla_opa.txt
cd "$(dirname "$0")/.."
token() { curl -s -X POST "localhost:8003/login" -H 'Content-Type: application/json' \
          -d "{\"sub\":\"$1\",\"password\":\"demo\"}" | sed -E 's/.*"token":"([^"]+)".*/\1/'; }
pedir() { curl -s -o /dev/null -w '%{http_code}' -X "$2" "localhost:8003$3" -H "Authorization: Bearer $1" \
          -H 'Content-Type: application/json' -d '{"titulo":"x"}'; }
fila() { printf '%-9s %-6s %-6s %-14s -> %s (esperado %s)\n' "$1" "$2" "$3" "$4" "$5" "$6"; }
curl -s -X POST localhost:8003/reset >/dev/null
ANA=$(token ana); DIEGO=$(token diego)
{
  echo "Prueba de falla segura (L4), modo hybrid, $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  fila "OPA arriba" ana   GET /documentos/1 "$(pedir "$ANA" GET /documentos/1)"   200
  fila "OPA arriba" diego GET /documentos/1 "$(pedir "$DIEGO" GET /documentos/1)" 404
  docker compose stop opa >/dev/null 2>&1
  fila "OPA caído" ana   GET   /documentos/1 "$(pedir "$ANA" GET /documentos/1)"     503
  fila "OPA caído" ana   PATCH /documentos/1 "$(pedir "$ANA" PATCH /documentos/1)"   503
  fila "OPA caído" diego GET   /documentos/1 "$(pedir "$DIEGO" GET /documentos/1)"   503
  docker compose start opa >/dev/null 2>&1; sleep 3
  fila "OPA vuelve" ana   GET /documentos/1 "$(pedir "$ANA" GET /documentos/1)"   200
  fila "OPA vuelve" diego GET /documentos/1 "$(pedir "$DIEGO" GET /documentos/1)" 404
  echo "Registros de la caída (logs/hybrid.jsonl, últimas decisiones con 503):"
  grep '"http_status": 503' logs/hybrid.jsonl | tail -3 | sed -E 's/.*"sub": "([a-z]+)".*"reasons": (\[[^]]*\]).*"http_status": ([0-9]+).*/  sub=\1 reasons=\2 http=\3/'
} | tee resultados/falla_opa.txt
curl -s -X POST localhost:8003/reset >/dev/null
