#!/bin/sh
# Uso: scripts/admin.sh estado | construir NOMBRE DEFINICION | activar NOMBRE | retirar NOMBRE | reintentar
. "$(dirname "$0")/lib.sh"
auth="X-Admin-Token: $ADMIN_TOKEN"
case "$1" in
  estado)     curl -sS -H "$auth" "$API/admin/estado" ;;
  construir)  curl -sS -H "$auth" -H 'Content-Type: application/json' \
                -d "{\"nombre\":\"$2\",\"definicion\":\"$3\"}" "$API/admin/indices" ;;
  activar)    curl -sS -i -X POST -H "$auth" "$API/admin/indices/$2/activar" ;;
  retirar)    curl -sS -i -X DELETE -H "$auth" "$API/admin/indices/$2" ;;
  reintentar) curl -sS -X POST -H "$auth" "$API/admin/reintentar" ;;
  *)          echo "uso: $0 estado|construir|activar|retirar|reintentar" >&2; exit 1 ;;
esac
echo
