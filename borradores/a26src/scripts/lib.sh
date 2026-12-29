#!/usr/bin/env bash
# Lo que comparten los scripts. Se corren desde la raíz del proyecto.
set -euo pipefail

CDN=http://localhost:8080
ORIGEN=http://localhost:8081
[ -f .env ] || { echo "falta .env: copia .env.example" >&2; exit 1; }
LAB_TOKEN=$(grep '^LAB_TOKEN=' .env | cut -d= -f2- | tr -d '\r')

# Recrea los contenedores: la caché vive dentro del de Nginx y empieza vacía.
levantar() {
  docker compose up -d --wait --force-recreate >/dev/null
  echo "-- arriba: modo=${CDN_MODO:-bueno} frescura=${FRESCURA:-60s} latencia=${LATENCIA:-0ms}"
}

# Estado, caché y ETag de una petición, sin el cuerpo.
mirar() {
  curl -s -o /dev/null -D - "$@" | tr -d '\r' \
    | grep -iE '^(HTTP/|x-cache-status|etag|cache-control|content-length)' || true
  echo
}

contadores() {
  curl -s -H "X-Token: $LAB_TOKEN" "$ORIGEN/admin/contadores"
  echo
}

reiniciar_contadores() {
  curl -s -X DELETE -H "X-Token: $LAB_TOKEN" "$ORIGEN/admin/contadores"
}

restaurar() {
  unset CDN_MODO FRESCURA LATENCIA BUG_PRIVADO
  levantar
}
