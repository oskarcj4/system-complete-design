#!/usr/bin/env bash
# Cold start: saca el modelo de memoria, mide la primera generación y después la segunda.
source "$(dirname "$0")/lib.sh"
curl -sS -H 'Content-Type: application/json' -d "{\"modelo\":\"$MODELO\"}" "$BASE/api/modelos/descargar"
sleep 2
for i in fria caliente; do
  printf '%-9s ' "$i"
  generar "$MODELO" "Saluda en una frase." 16 | fila
done
curl -sS "$BASE/api/modelos" | jq '.enMemoria'
