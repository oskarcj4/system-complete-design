#!/usr/bin/env bash
# Falla 2: el reloj del generador retrocede un minuto.
. "$(dirname "$0")/lib.sh"
api POST /api/tweets 2 '{"body":"antes"}'
curl -sS -X POST "$API/lab/clock?offsetMs=-60000"; echo
api POST /api/tweets 2 '{"body":"con el reloj atrasado"}'
curl -sS -X POST "$API/lab/clock?offsetMs=0"; echo
api POST /api/tweets 2 '{"body":"después"}'
sql "SELECT id, body FROM tweets ORDER BY id DESC LIMIT 3"
