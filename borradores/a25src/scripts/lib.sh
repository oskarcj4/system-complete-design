# Funciones comunes de los scripts. Se cargan con: source scripts/lib.sh
set -euo pipefail

# crear TITULO -> imprime el id del documento nuevo
crear() {
  curl -fsS -X POST http://localhost:8080/api/docs -H 'Content-Type: application/json' \
    -d "{\"title\":\"$1\"}" | sed -E 's/.*"id":"([^"]+)".*/\1/'
}

# leer PUERTO DOC -> revisión, texto y dueño
leer() {
  curl -fsS "http://localhost:$1/api/docs/$2"
  echo
}

# teclear PUERTO DOC PESTANA SEQ BASE TEXTO [SEGUNDOS]
teclear() {
  java scripts/Teclear.java "$@"
}

# sql "CONSULTA"
sql() {
  docker compose exec -T postgres psql -U docs -d docs -c "$1"
}
