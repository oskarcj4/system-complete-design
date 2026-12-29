# Lo que comparten los scripts. Se carga con: source "$(dirname "$0")/lib.sh"
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

BASE=http://localhost:8080
PASS=$(grep '^LAB_PASSWORD=' .env | cut -d= -f2- | tr -d '\r')

# api USUARIO METODO RUTA [CUERPO] [CABECERA]. Imprime el cuerpo y en otra línea el código HTTP.
api() {
  local args=(-sS -u "$1:$PASS" -X "$2" -H 'X-Requested-With: script' -w '\n%{http_code}')
  [ -n "${4:-}" ] && args+=(-H 'Content-Type: application/json' -d "$4")
  [ -n "${5:-}" ] && args+=(-H "$5")
  curl "${args[@]}" "$BASE$3"
}

sql() {
  docker compose exec -T postgres psql -U app -d app -tAc "$1"
}

# Deja el tablero vacío: nada en curso y ningún repartidor disponible.
limpiar() {
  sql "UPDATE couriers SET order_id = NULL, available = false" >/dev/null
  sql "UPDATE orders SET status = 'DELIVERED' WHERE status IN ('PAID', 'ASSIGNED', 'PICKED_UP')" >/dev/null
  docker compose exec -T redis redis-cli DEL couriers:pos couriers:seen >/dev/null
}

# posicion REPARTIDOR [LATITUD] [LONGITUD]. Vale 30 s: después el repartidor deja de recibir pedidos.
posicion() {
  api "$1" POST /couriers/me/location "{\"lat\": ${2:-14.6360}, \"lon\": ${3:--90.5069}}" >/dev/null
}

disponible() {
  posicion "$1"
  api "$1" POST /couriers/me/available '{"available": true}' >/dev/null
}

# pedir CLIENTE: crea un pedido de una pizza e imprime su id.
pedir() {
  local dish
  dish=$(sql "SELECT id FROM dishes WHERE name = 'Pizza margarita'" | tr -d '\r')
  api "$1" POST /orders "{\"items\": [{\"dishId\": $dish, \"quantity\": 1}]}" |
    grep -o '"id":[0-9]*' | head -1 | cut -d: -f2
}

# pagar CLIENTE PEDIDO CLAVE [TOKEN]
pagar() {
  api "$1" POST "/orders/$2/pay" "{\"token\": \"${4:-tok_ok}\"}" "Idempotency-Key: $3"
}

tablero() {
  sql "SELECT id, status, coalesce(courier_id, '-') FROM orders ORDER BY id DESC LIMIT ${1:-2}"
}
