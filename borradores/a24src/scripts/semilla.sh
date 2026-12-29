#!/usr/bin/env bash
# Borra los datos y crea las 101 cuentas.
. "$(dirname "$0")/lib.sh"
docker compose exec -T postgres psql -U app -d app -q -v ON_ERROR_STOP=1 < scripts/semilla.sql
rcli FLUSHALL
docker compose restart worker
sql "SELECT handle, followers_count, celebrity FROM users WHERE id <= 3 ORDER BY id"
