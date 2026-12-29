#!/usr/bin/env bash
# Falla 1: el worker muere entre la primera y la segunda página del fan-out.
. "$(dirname "$0")/lib.sh"
calentar $(seq 3 42)
docker compose exec -T worker touch /tmp/detener-fanout-pagina-2
ID=$(publicar 2 "el worker va a morir")
sleep 3
M=$(pad "$ID")
echo "worker:"; docker compose ps -a --format '{{.State}}' worker
echo "seguidor 3 (página 1):  $(rcli ZSCORE tl:3 "$M")"
echo "seguidor 42 (página 2): $(rcli ZSCORE tl:42 "$M")"
echo "sin confirmar:"; rcli XPENDING fanout fanout

docker compose start worker
echo "Espero a que venza claim-idle (10 s)..."
sleep 30
echo "seguidor 42 (página 2): $(rcli ZSCORE tl:42 "$M")"
echo "entradas en la timeline del seguidor 3: $(rcli ZCARD tl:3)"
echo "sin confirmar:"; rcli XPENDING fanout fanout
