#!/usr/bin/env bash
# Diez personas piden a la vez. Nadie pregunta después, así que los que esperan
# se abandonan solos pasado el heartbeat y recuperan su reserva.
. "$(dirname "$0")/lib.sh"

for u in ana beto carla dario elena fabio gina hugo ines juan; do
  pedir "$u" "Cuenta del uno al diez" &
done
wait
docker compose exec -T redis redis-cli ZRANGE queue 0 -1
