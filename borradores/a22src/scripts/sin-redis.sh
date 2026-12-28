#!/usr/bin/env bash
# Pausa Redis, pide, y lo reanuda.
. "$(dirname "$0")/lib.sh"

docker compose pause redis
trap 'docker compose unpause redis' EXIT
pedir ana "Di hola" || true
