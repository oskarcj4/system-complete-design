#!/usr/bin/env bash
# Falla 4: la red se corta antes del ack y la pestaña reenvía el mismo cambio, con el mismo número.
source scripts/lib.sh

DOC=$(crear "reconexión")
teclear 8080 "$DOC" ana 1 - "hola "
echo "== se manda y se corta sin esperar el ack"
teclear 8080 "$DOC" ana 2 1 "PENDIENTE " 0
sleep 1
echo "== reconecta por la otra réplica y reenvía"
teclear 8081 "$DOC" ana 2 1 "PENDIENTE "
leer 8080 "$DOC"
sql "SELECT rev, client_id, seq, op FROM revisions WHERE doc_id = '$DOC' ORDER BY rev"
