#!/usr/bin/env bash
# Mata la api a mitad de una generación y mira qué pasa con la reserva.
. "$(dirname "$0")/lib.sh"

saldo ana
out=$(pedir ana "Escribe un cuento largo sobre un faro, con muchos detalles")
echo "$out"
id=$(echo "$out" | grep -oE '"id":"[^"]+"' | cut -d'"' -f4)
sleep 2
echo "Reservas abiertas:"
docker compose exec -T redis redis-cli ZRANGE reservations 0 -1 WITHSCORES
docker compose kill api
docker compose up -d api
echo "Espera un lease (30 s) y un barrido (5 s)..."
sleep 45
echo "Reservas abiertas:"
docker compose exec -T redis redis-cli ZRANGE reservations 0 -1 WITHSCORES
docker compose exec -T redis redis-cli GET lock:gen
ver ana "$id"
docker compose logs api | grep Barrido || true
