#!/usr/bin/env bash
# Falla 4: el worker está detenido. Los pedidos se siguen aceptando y nada se pierde.
source "$(dirname "$0")/lib.sh"

limpiar
docker compose stop worker
id=$(pedir ana)
echo "--- Pago con el worker detenido:"
pagar ana "$id" "f4-$id"; echo
echo "--- El pedido espera, y sus eventos también:"
tablero 1
sql "SELECT count(*) FROM outbox WHERE order_id = $id AND published_at IS NULL"

disponible carlos
docker compose start worker
docker compose up -d --wait worker
posicion carlos
sleep 5

echo "--- Con el worker de vuelta:"
tablero 1
sql "SELECT count(*) FROM notifications WHERE order_id = $id"

echo "--- El mismo evento publicado otra vez:"
sql "UPDATE outbox SET published_at = NULL WHERE order_id = $id" >/dev/null
sleep 3
sql "SELECT count(*) FROM notifications WHERE order_id = $id"
