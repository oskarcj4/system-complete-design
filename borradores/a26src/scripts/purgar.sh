#!/usr/bin/env bash
# Purga sin NGINX Plus. Uso:
#   ./scripts/purgar.sh renovar '/img/1?w=640'   pide la URL al origen y reemplaza la copia
#   ./scripts/purgar.sh borrar  '/img/1?w=640'   borra el archivo de la copia
source "$(dirname "$0")/lib.sh"

accion=${1:?renovar o borrar}
ruta=${2:?la ruta con sus parámetros, entre comillas}

case "$accion" in
  renovar)
    mirar -H "X-Purgar: $LAB_TOKEN" "$CDN$ruta"
    ;;
  borrar)
    # El nombre del archivo es el MD5 de la clave; levels=1:2 usa sus últimos caracteres.
    md5=$(printf '%s' "httporigen$ruta" | md5sum | cut -c1-32)
    archivo="/var/cache/nginx/fotos/${md5:31:1}/${md5:29:2}/$md5"
    MSYS_NO_PATHCONV=1 docker compose exec -T cdn rm -f "$archivo"
    echo "borrado $archivo"
    ;;
  *)
    echo "acción desconocida: $accion" >&2
    exit 1
    ;;
esac
