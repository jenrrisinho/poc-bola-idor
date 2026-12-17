#!/usr/bin/env bash
# Prueba rápida: mismo caso en los tres modos. NO es la medición final (esa usa la referencia Π* independiente, ver VALIDACION.md).
# Uso: bash pruebas/humo.sh   (con docker compose levantado)
declare -A PUERTO=([none]=8001 [rbac]=8002 [hybrid]=8003)
token() { curl -s -X POST "localhost:$1/login" -H 'Content-Type: application/json' \
          -d "{\"sub\":\"$2\",\"password\":\"demo\"}" | sed -E 's/.*"token":"([^"]+)".*/\1/'; }
caso() {  # usuario método ruta esperado_hybrid descripción
  local fila="" ; for m in none rbac hybrid; do
    p=${PUERTO[$m]}; curl -s -X POST "localhost:$p/reset" >/dev/null
    t=$(token "$p" "$1")
    c=$(curl -s -o /dev/null -w '%{http_code}' -X "$2" "localhost:$p$3" -H "Authorization: Bearer $t" \
        -H 'Content-Type: application/json' -d '{"titulo":"x","alias":"x"}')
    fila+=" $c"; done
  local ok="ok"; [[ ${fila##* } == "$4" ]] || ok="FALLA"
  printf '%-6s %-6s %-17s none/rbac/hybrid:%s  (esperado hybrid %s) %s  %s\n' "$1" "$2" "$3" "$fila" "$4" "$ok" "$5"
}
echo "== Tabla 11 del T1 =="
for u in ana beto carla; do for d in 1 2; do for m in GET PATCH DELETE; do
  esp=404
  [[ $u == ana && $d == 1 || $u == beto && $d == 2 ]] && esp=200
  [[ $u == carla && $d == 1 && $m == GET ]] && esp=200
  caso $u $m /documentos/$d $esp ""
done; done; done
echo "== Una por regla =="
caso ana   DELETE /documentos/3   403 "P2: no es borrador"
caso ana   PATCH  /documentos/4   403 "P5: cerrado"
caso fabio GET    /documentos/6   403 "P4: suspendido"
caso elena GET    /documentos/2   404 "P6: ticket hacia otra org"
caso diego GET    /documentos/1   404 "otra org y no es dueño"
caso ana   PATCH  /cuentas/1      200 "alias propio"
caso ana   PATCH  /cuentas/4      403 "P5: cuenta cerrada"
caso ana   GET    /movimientos/3  404 "movimiento ajeno"
caso carla GET    /movimientos/1  200 "P3: ticket sobre la cuenta 1"
caso ana   GET    /documentos/99  404 "no existe"
echo "sin token: $(curl -s -o /dev/null -w '%{http_code}' localhost:8003/documentos/1) (esperado 401)"
