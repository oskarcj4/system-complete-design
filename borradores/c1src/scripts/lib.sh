# Funciones comunes. Se carga con: . "$(dirname "$0")/lib.sh"
API="${API:-http://localhost:8080}"
CLAVE="${CLAVE:-tk_demo_norte}"

nueva_clave() {
  cat /proc/sys/kernel/random/uuid 2>/dev/null || uuidgen
}

# pagar <Idempotency-Key> <centavos> [payment_method]: imprime status, headers y body.
pagar() {
  curl -sS -i -X POST "$API/v1/payments" \
    -H "Authorization: Bearer $CLAVE" \
    -H "Idempotency-Key: $1" \
    -H "Content-Type: application/json" \
    -d "{\"order_ref\":\"pedido-$2\",\"amount\":$2,\"currency\":\"usd\",\"payment_method\":\"${3:-pm_card_visa}\"}"
  echo
}

# sql <contenedor> <consulta>: psql como dueño, dentro del contenedor.
sql() {
  docker compose exec -T "$1" psql -U app -d app -c "$2"
}
