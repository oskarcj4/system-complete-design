#!/bin/sh
# Uso: scripts/buscar.sh "zanahorria" [auto|pg|es]
. "$(dirname "$0")/lib.sh"
curl -sS -G "$API/buscar" --data-urlencode "q=$1" -d "motor=${2:-auto}" -d size=5
echo
