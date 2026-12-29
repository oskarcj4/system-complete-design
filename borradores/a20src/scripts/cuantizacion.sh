#!/usr/bin/env bash
# El mismo modelo en q4_K_M y en q8_0, con el mismo prompt. TAMANO=1.5b para el grande.
source "$(dirname "$0")/lib.sh"
TAMANO=${TAMANO:-0.5b}
for q in q4_K_M q8_0; do
  m="qwen2.5:${TAMANO}-instruct-$q"
  generar "$m" "Hola" 1 >/dev/null      # la carga no entra en la comparación
  for i in 1 2 3; do
    printf '%-34s %s ' "$m" "$i"
    generar "$m" "Explica qué es un índice en una base de datos." 128 | fila
  done
done
echo "Tamaño en disco:"
curl -sS "$BASE/api/modelos" | jq -r '.enDisco[] | "\(.name)  \(.size) B  \(.details.quantization_level)"'
