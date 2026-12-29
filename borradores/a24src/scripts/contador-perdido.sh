#!/usr/bin/env bash
# Falla 3: Redis pierde las sumas que todavía no se volcaron.
. "$(dirname "$0")/lib.sh"
ID=$(publicar 2 "veinte likes")
docker compose stop worker
for u in $(seq 3 22); do api PUT "/api/tweets/$ID/like" "$u" > /dev/null; done
echo "pendiente en Redis: $(rcli HGET likes:pending "$ID")"
rcli DEL likes:pending
docker compose start worker
sleep 3
echo "se muestra:"; sql "SELECT coalesce((SELECT likes FROM tweet_counts WHERE tweet_id = $ID), 0)"
echo "filas en likes:"; sql "SELECT count(*) FROM likes WHERE tweet_id = $ID"
echo "Espero a la conciliación (cada 30 s)..."
sleep 45
echo "se muestra:"; sql "SELECT likes FROM tweet_counts WHERE tweet_id = $ID"
