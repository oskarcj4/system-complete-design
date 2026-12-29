#!/bin/bash
# El cliente se va a los N segundos (por defecto 3). Después se mira qué quedó guardado.
cd "$(dirname "$0")/.." && source scripts/lib.sh
conv=$(new_conversation)
post "$conv" "$(uuid)" "Escribe un cuento largo sobre un tren." --max-time "${1:-3}"
echo
sleep 5
estados "$conv"
