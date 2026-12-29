#!/bin/bash
# Envía un mensaje y muestra cada línea del stream con la hora en que llegó.
cd "$(dirname "$0")/.." && source scripts/lib.sh
conv=${CONV:-$(new_conversation)}
echo "conversación $conv"
post "$conv" "$(uuid)" "${1:-Cuenta del uno al veinte en palabras.}" |
  while IFS= read -r line; do
    [ -n "$line" ] && echo "$(date +%T.%3N) $line"
  done
estados "$conv"
