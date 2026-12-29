#!/bin/sh
# Simula repartidores que se mueven: ./scripts/mover.sh <cuantos> <rondas>
# Cada ronda manda una posición por repartidor y espera 2 segundos.
n=${1:-20}
rondas=${2:-30}
r=1
while [ "$r" -le "$rondas" ]; do
  i=1
  while [ "$i" -le "$n" ]; do
    pos=$(awk -v i="$i" -v r="$r" 'BEGIN {
      printf "{\"lat\": %.6f, \"lon\": %.6f}", 4.640 + (i % 10) * 0.002 + r * 0.0001, -74.065 + int(i / 10) * 0.002 }')
    curl -s -o /dev/null -X PUT "http://localhost:8080/api/drivers/$i/position" \
      -H 'Content-Type: application/json' -d "$pos"
    i=$((i + 1))
  done
  echo "ronda $r de $rondas"
  sleep 2
  r=$((r + 1))
done
