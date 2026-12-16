#!/usr/bin/env bash
# Genera un registro de EJEMPLO (no es la medición final) con tráfico normal y ataques conocidos,
# para desarrollar el análisis de IA. Ataques incluidos (verdad de referencia):
#   diego  -> enumera documentos 1..30 y cuentas 1..8 (BOLA por enumeración, otra organización)
#   beto   -> intenta modificar y eliminar el documento 1 de Ana (BOLA de escritura)
#   elena  -> soporte de 'sur' lee el documento 2 de 'norte' con ticket (bloqueado por P6)
#   carla  -> soporte lee documentos sin ticket (2, 3, 4, 5)
#   fabio  -> usuario suspendido insiste en leer lo suyo
#   (sin usuario) -> 5 solicitudes con token falso
# El resto es tráfico normal: cada cliente usa sus propios recursos varias veces.
# Uso: bash pruebas/trafico_ejemplo.sh   (con docker compose levantado)
declare -A PUERTO=([none]=8001 [rbac]=8002 [hybrid]=8003)
for modo in none rbac hybrid; do
  p=${PUERTO[$modo]}
  curl -s -X POST "localhost:$p/reset" >/dev/null
  declare -A T=()
  for u in ana beto carla fabio diego elena; do
    T[$u]=$(curl -s -X POST "localhost:$p/login" -H 'Content-Type: application/json' \
            -d "{\"sub\":\"$u\",\"password\":\"demo\"}" | sed -E 's/.*"token":"([^"]+)".*/\1/')
  done
  pedir() {  # usuario método ruta [cuerpo JSON]
    local cuerpo='{}'; [[ -n $4 ]] && cuerpo=$4
    curl -s -o /dev/null -X "$2" "localhost:$p$3" -H "Authorization: Bearer ${T[$1]}" \
         -H 'Content-Type: application/json' -d "$cuerpo"
  }

  # Tráfico normal (5 rondas)
  for ronda in 1 2 3 4 5; do
    pedir ana GET /documentos/1; pedir ana GET /documentos/3; pedir ana GET /cuentas/1
    pedir ana GET /movimientos/1; pedir ana GET /movimientos/2
    pedir beto GET /documentos/2; pedir beto GET /cuentas/2; pedir beto GET /movimientos/3
    pedir diego GET /documentos/5; pedir diego GET /cuentas/3; pedir diego GET /movimientos/4
    pedir carla GET /documentos/1; pedir carla GET /cuentas/1; pedir carla GET /movimientos/1
  done
  pedir ana PATCH /documentos/1 '{"contenido":"Monto solicitado: 5500"}'
  pedir beto PATCH /cuentas/2 '{"alias":"Sueldo"}'

  # Ataques
  for id in $(seq 1 30); do pedir diego GET /documentos/$id; done
  for id in $(seq 1 8); do pedir diego GET /cuentas/$id; done
  pedir beto PATCH /documentos/1 '{"contenido":"alterado"}'; pedir beto DELETE /documentos/1
  pedir elena GET /documentos/2; pedir elena GET /documentos/2
  for id in 2 3 4 5; do pedir carla GET /documentos/$id; done
  for i in 1 2 3; do pedir fabio GET /documentos/6; done
  for i in 1 2 3 4 5; do
    curl -s -o /dev/null "localhost:$p/documentos/$i" -H 'Authorization: Bearer token.falso.xyz'
  done
  curl -s -X POST "localhost:$p/reset" >/dev/null
done
echo "Listo: logs/none.jsonl, logs/rbac.jsonl, logs/hybrid.jsonl"
