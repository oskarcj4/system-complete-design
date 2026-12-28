#!/usr/bin/env bash
# Pausa Redis, pide, lo reanuda y mira qué quedó.
. "$(dirname "$0")/lib.sh"

saldo ana
docker compose pause redis
trap 'docker compose unpause redis' EXIT
pedir ana "Di hola" || true
docker compose unpause redis
trap - EXIT
sleep 2
saldo ana
echo "Turno y reservas después de reanudar:"
docker compose exec -T redis redis-cli GET lock:gen
docker compose exec -T redis redis-cli ZRANGE reservations 0 -1
