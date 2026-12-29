#!/usr/bin/env bash
# Falla 4: 50 peticiones a la vez por una imagen que no está en la caché.
source "$(dirname "$0")/lib.sh"

probar() {
  reiniciar_contadores
  seq 50 | xargs -P 50 -I{} curl -s -o /dev/null -w '%{http_code}\n' "$CDN/img/5?w=1200" \
    | sort | uniq -c
  echo "lo que llegó al origen:"; contadores
}

export CDN_MODO=sin-lock LATENCIA=2s
levantar; probar

export CDN_MODO=bueno LATENCIA=2s
levantar; probar

restaurar
