#!/usr/bin/env bash
# Una generación corta. MODELO=... bash scripts/medir.sh "tu pregunta"
source "$(dirname "$0")/lib.sh"
respuesta=$(generar "$MODELO" "${1:-Explica qué es una cola en tres frases.}" 64)
printf '%s\n' "$respuesta" | jq .
printf '%s\n' "$respuesta" | fila
