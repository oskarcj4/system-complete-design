#!/usr/bin/env bash
# Falla 2: el proveedor cobra y no contesta, y el cliente insiste.
source "$(dirname "$0")/lib.sh"

limpiar
id=$(pedir ana)
key="f2-$id"

echo "--- 1. El proveedor no contesta:"
pagar ana "$id" "$key" tok_timeout; echo
echo "--- 2. Reintento con la misma clave:"
pagar ana "$id" "$key" tok_timeout; echo
echo "--- 3. Otra vez:"
pagar ana "$id" "$key" tok_timeout; echo
echo "--- 4. La misma clave con otro token:"
pagar ana "$id" "$key" tok_ok; echo
echo "--- 5. Una clave nueva para un pedido ya pagado:"
pagar ana "$id" "$key-bis" tok_ok; echo

echo "--- Cobros del proveedor para el pedido $id:"
sql "SELECT count(*) FROM provider_charges c JOIN payments p ON p.id::text = c.provider_key WHERE p.order_id = $id"
