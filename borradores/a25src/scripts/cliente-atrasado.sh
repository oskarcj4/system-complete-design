#!/usr/bin/env bash
# Falla 2: una pestaña manda un cambio escrito sobre la revisión 0 cuando el documento va por la 5.
source scripts/lib.sh

DOC=$(crear "cliente atrasado")
for i in 1 2 3 4 5; do
  teclear 8080 "$DOC" ana "$i" - "a$i "
done
leer 8080 "$DOC"
echo "== Beto escribe sobre la revisión 0"
teclear 8081 "$DOC" beto 1 0 "de-beto "
leer 8080 "$DOC"
sql "SELECT rev, user_name, op FROM revisions WHERE doc_id = '$DOC' ORDER BY rev"
