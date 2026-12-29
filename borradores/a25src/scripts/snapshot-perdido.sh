#!/usr/bin/env bash
# Falla 3: se corrompe el último snapshot y después se borran todos. Sin R2: actúa sobre el volumen.
source scripts/lib.sh

DOC=$(crear "snapshot perdido")
for i in $(seq 1 12); do
  teclear 8080 "$DOC" ana "$i" - "$i "
done
sql "SELECT rev, object_key FROM snapshots WHERE doc_id = '$DOC' ORDER BY rev"
echo "== antes"
leer 8080 "$DOC"

docker compose exec -T app1 sh -c "echo basura > /data/snapshots/docs/$DOC/snap/000000000010.txt"
echo "== con el último corrupto"
leer 8080 "$DOC"

docker compose exec -T app1 sh -c "rm /data/snapshots/docs/$DOC/snap/*.txt"
echo "== sin ninguno"
leer 8080 "$DOC"
docker compose logs app1 | grep 'inservible' || true
