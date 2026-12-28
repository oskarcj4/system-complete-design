#!/usr/bin/env bash
# Falla 3: el origen se cae cuando la copia ya venció.
source "$(dirname "$0")/lib.sh"

probar() {
  echo "con el origen arriba:";  mirar "$CDN/img/1?w=640"
  docker compose stop origen >/dev/null
  echo "esperando a que la copia venza..."; sleep 8
  echo "origen caído, copia vencida:"; mirar "$CDN/img/1?w=640"
  echo "origen caído, nunca pedida:";  mirar "$CDN/img/2?w=640"
}

export CDN_MODO=sin-stale FRESCURA=5s
levantar; probar

export CDN_MODO=bueno FRESCURA=5s
levantar; probar

restaurar
