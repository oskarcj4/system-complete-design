# Funciones comunes. Se carga con: . "$(dirname "$0")/lib.sh"
set -euo pipefail
BASE=http://localhost:8080
ENV_FILE="$(dirname "${BASH_SOURCE[0]}")/../.env"

# La clave de una persona, leída de .env sin ejecutar el archivo.
key_of() {
  grep '^LAB_KEYS=' "$ENV_FILE" | cut -d= -f2- | tr ',' '\n' | grep "^$1:" | cut -d: -f2- | tr -d '\r'
}

# pedir persona "prompt": imprime el cuerpo y, al final, el código HTTP y Retry-After.
pedir() {
  local body
  body=$(printf '{"prompt":"%s"}' "$2")
  curl -sS -X POST "$BASE/v1/jobs" \
    -H "Authorization: Bearer $(key_of "$1")" \
    -H 'Content-Type: application/json' \
    -d "$body" \
    -w '\nHTTP %{http_code} Retry-After=%header{retry-after}\n'
}

ver() {
  curl -sS "$BASE/v1/jobs/$2" -H "Authorization: Bearer $(key_of "$1")"
  echo
}

saldo() {
  curl -sS "$BASE/v1/me" -H "Authorization: Bearer $(key_of "$1")"
  echo
}
