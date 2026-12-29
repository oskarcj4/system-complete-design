#!/usr/bin/env bash
# Reconstruye la tabla de reportes leyendo el log otra vez. El grupo tiene que estar sin miembros.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
docker compose stop reports
kafka kafka-consumer-groups.sh --group reportes --topic cobros --reset-offsets --to-earliest --execute
sql "BEGIN; DELETE FROM processed_events WHERE consumer = 'reportes'; TRUNCATE period_totals; COMMIT;"
docker compose start reports
