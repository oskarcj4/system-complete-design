#!/usr/bin/env bash
# Ocupa el turno con ana, encola a beto y no vuelve a preguntar por beto.
. "$(dirname "$0")/lib.sh"

pedir ana "Escribe un cuento largo sobre un faro, con muchos detalles"
saldo beto
pedir beto "Di hola en una frase"
saldo beto
echo "Cola:"
docker compose exec -T redis redis-cli ZRANGE queue 0 -1
echo "Espera un heartbeat (15 s) y un barrido (5 s)..."
sleep 22
echo "Cola:"
docker compose exec -T redis redis-cli ZRANGE queue 0 -1
saldo beto
docker compose logs api | grep Barrido || true
