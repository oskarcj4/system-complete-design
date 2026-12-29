#!/usr/bin/env bash
# Falla 1: app1 se congela entre decidir y escribir, app2 toma el documento y app1 despierta.
source scripts/lib.sh

PAUSE_APP1=3s docker compose up -d --wait app1
DOC=$(crear "dos dueños")
teclear 8080 "$DOC" ana 1 - "uno "
echo "== dueño y época"
leer 8081 "$DOC"
sql "SELECT epoch, head_rev FROM documents WHERE id = '$DOC'"

echo "== Ana escribe por app1, y app1 se congela antes de guardar"
teclear 8080 "$DOC" ana 2 - "DE-APP1 " 0
sleep 1
docker compose pause app1
sleep 12                                   # el lease dura 10 s

echo "== Beto escribe por app2, que toma el documento"
teclear 8081 "$DOC" beto 1 - "DE-APP2 "
sql "SELECT epoch, head_rev FROM documents WHERE id = '$DOC'"

echo "== app1 despierta"
docker compose unpause app1
sleep 6
leer 8081 "$DOC"
sql "SELECT rev, user_name, epoch, op FROM revisions WHERE doc_id = '$DOC' ORDER BY rev"
docker compose logs app1 | grep -E 'época vieja|lease perdido' || true

docker compose up -d --wait app1           # sin la pausa
