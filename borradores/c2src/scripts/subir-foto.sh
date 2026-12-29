#!/usr/bin/env bash
# Sube una foto JPEG a un plato con una URL firmada.
# Uso: scripts/subir-foto.sh ID_DEL_PLATO foto.jpg
foto=$(realpath "${2:?falta la foto}")
source "$(dirname "$0")/lib.sh"

url=$(api rita POST "/dishes/admin/${1:?falta el id del plato}/photo-url" |
  grep -o '"uploadUrl":"[^"]*"' | cut -d'"' -f4)

echo "--- Subida a la URL firmada:"
curl -sS -o /dev/null -w '%{http_code}\n' -X PUT -H 'Content-Type: image/jpeg' --data-binary "@$foto" "$url"

echo "--- La misma URL con el vencimiento alargado:"
curl -sS -o /dev/null -w '%{http_code}\n' -X PUT --data-binary "@$foto" "${url/exp=/exp=9}"
