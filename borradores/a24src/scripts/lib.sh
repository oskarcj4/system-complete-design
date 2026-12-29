# Funciones que usan los demás scripts. Se carga con: . "$(dirname "$0")/lib.sh"
set -euo pipefail
cd "$(dirname "$0")/.."
API=http://localhost:8080

# api MÉTODO ruta usuario [cuerpo]: imprime el cuerpo de la respuesta y, en otra línea, el estado.
api() {
  local extra=()
  if [ $# -ge 4 ]; then extra=(-H 'Content-Type: application/json' -d "$4"); fi
  curl -sS -X "$1" -H "X-User: $3" "${extra[@]}" -w '\nHTTP %{http_code}\n' "$API$2"
}

sql() { docker compose exec -T postgres psql -U app -d app -tAc "$1"; }

rcli() { docker compose exec -T redis redis-cli "$@"; }

# El miembro de la timeline: el id rellenado a 19 cifras.
pad() { printf '%019d' "$1"; }

# publicar usuario texto: imprime solo el id del tweet.
publicar() {
  api POST /api/tweets "$1" "{\"body\":\"$2\"}" | sed -n 's/.*"id":"\([0-9]*\)".*/\1/p'
}

# Leer una vez construye la timeline: el fan-out no escribe en las que no existen.
calentar() {
  local u
  for u in "$@"; do api GET /api/timeline "$u" > /dev/null; done
}
