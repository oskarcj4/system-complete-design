#!/usr/bin/env bash
# Falla 4: Redis pierde una timeline.
. "$(dirname "$0")/lib.sh"
calentar 3
publicar 2 "esto tiene que volver" > /dev/null
sleep 3
echo "antes: $(rcli ZCARD tl:3) entradas"
rcli DEL tl:3
echo "borrada: $(rcli EXISTS tl:3)"
api GET '/api/timeline?limit=3' 3
echo "después: $(rcli ZCARD tl:3) entradas"
docker compose logs api | grep "Reconstruí la timeline de 3 " | tail -n 1
