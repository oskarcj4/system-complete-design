#!/usr/bin/env bash
# Falla 3: la réplica se atrasa (aquí, se le pausa la aplicación del WAL) y lees justo después de escribir.
. "$(dirname "$0")/lib.sh"
sql replica "SELECT pg_wal_replay_pause()"
respuesta=$(pagar "$(nueva_clave)" 4300)
echo "$respuesta"
id=$(echo "$respuesta" | grep -o '"id":"[^"]*"' | head -1 | cut -d'"' -f4)
lsn=$(echo "$respuesta" | grep -i '^Pasarela-LSN:' | cut -d' ' -f2 | tr -d '\r')
echo "--- sin Pasarela-Min-LSN ---"
curl -sS -i "$API/v1/payments/$id" -H "Authorization: Bearer $CLAVE"; echo
echo "--- con Pasarela-Min-LSN: $lsn ---"
curl -sS -i "$API/v1/payments/$id" -H "Authorization: Bearer $CLAVE" -H "Pasarela-Min-LSN: $lsn"; echo
sql replica "SELECT pg_wal_replay_resume()"
