#!/usr/bin/env bash
# Falla 2: la clave de caché no distingue una variante de otra.
source "$(dirname "$0")/lib.sh"

probar() {
  for w in 1200 320; do
    echo "pido w=$w"
    mirar "$CDN/img/1?w=$w"
  done
}

export CDN_MODO=sin-variante
levantar; probar

export CDN_MODO=bueno
levantar; probar

restaurar
