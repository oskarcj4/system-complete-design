#!/bin/bash
# El doble clic: dos envíos a la vez con la misma clave.
cd "$(dirname "$0")/.." && source scripts/lib.sh
conv=$(new_conversation)
key=$(uuid)
for i in 1 2; do
  post "$conv" "$key" "Di hola." -o /dev/null -w "envío $i: HTTP %{http_code}\n" &
done
wait
estados "$conv"
