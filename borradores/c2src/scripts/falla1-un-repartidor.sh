#!/usr/bin/env bash
# Falla 1: dos pedidos pagados casi a la vez y un solo repartidor.
source "$(dirname "$0")/lib.sh"

limpiar
disponible carlos
uno=$(pedir ana)
dos=$(pedir beto)
pagar ana "$uno" "f1-$uno" >/dev/null &
pagar beto "$dos" "f1-$dos" >/dev/null &
wait
sleep 3

echo "--- Con un solo repartidor (id | estado | repartidor):"
tablero

asignado=$(sql "SELECT id FROM orders WHERE status = 'ASSIGNED' AND id IN ($uno, $dos)" | tr -d '\r')
api carlos POST "/couriers/me/orders/$asignado/pickup" >/dev/null
api carlos POST "/couriers/me/orders/$asignado/deliver" >/dev/null
posicion carlos
sleep 3

echo "--- Después de entregar el pedido $asignado:"
tablero
