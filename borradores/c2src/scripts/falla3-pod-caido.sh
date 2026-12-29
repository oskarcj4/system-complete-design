#!/usr/bin/env bash
# Falla 3: muere la réplica que sostiene tu WebSocket.
# Uso: scripts/falla3-pod-caido.sh api1   (la que aparece como "por api1" en la página)
# Antes: scripts/limpiar.sh, abre http://localhost:8080 como ana y haz un pedido.
source "$(dirname "$0")/lib.sh"

victima=${1:?di qué réplica: api1 o api2}

disponible carlos
sleep 2
docker compose kill "$victima"

echo "--- La api sigue contestando por la otra réplica:"
for i in 1 2 3 4; do
  api ana GET /notifications | tail -1
  echo
done

echo "--- El repartidor avanza. La posición tiene que moverse en la página:"
for i in $(seq 1 10); do
  posicion carlos "14.63$((60 - i))" -90.5069
  sleep 2
done

echo "Cuando termines: docker compose start $victima"
