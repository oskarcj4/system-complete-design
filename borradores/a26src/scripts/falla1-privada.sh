#!/usr/bin/env bash
# Falla 1: una respuesta privada queda en la caché compartida.
source "$(dirname "$0")/lib.sh"

probar() {
  echo "Ana:";  curl -s -b usuario=ana  "$CDN/privado/cuenta"; echo
  echo "Beto:"; curl -s -b usuario=beto "$CDN/privado/cuenta"; echo
  mirar -b usuario=beto "$CDN/privado/cuenta"
}

export CDN_MODO=privada BUG_PRIVADO=true
levantar; probar

echo "== Solo con la regla de Nginx (el origen sigue mal) =="
export CDN_MODO=bueno
levantar; probar

echo "== Solo con las cabeceras del origen (Nginx sin la regla) =="
export CDN_MODO=privada BUG_PRIVADO=false
levantar; probar

restaurar
