#!/usr/bin/env bash
# Falla 1: el mismo pago enviado dos veces a la vez, y una tercera vez después.
. "$(dirname "$0")/lib.sh"
clave=$(nueva_clave)
echo "Idempotency-Key: $clave"
pagar "$clave" 4100 &
pagar "$clave" 4100 &
wait
echo "--- tercera vez, con la misma clave ---"
pagar "$clave" 4100
sql postgres "SELECT p.id, p.status, count(t.id) AS asientos
  FROM idempotency_keys k JOIN payments p ON p.id = k.payment_id
  LEFT JOIN ledger_tx t ON t.payment_id = p.id
  WHERE k.idem_key = '$clave' GROUP BY p.id"
