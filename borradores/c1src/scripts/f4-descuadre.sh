#!/usr/bin/env bash
# Falla 4: un bug escribe un asiento al que le falta un centavo, con el rol de la api. La base lo rechaza.
# Necesita al menos un pago aprobado (bash scripts/pagar.sh).
como_api() {
  docker compose exec -T -e PGPASSWORD="${DB_API_PASSWORD:-api-local}" postgres \
    psql -h 127.0.0.1 -U pasarela_api -d app "$@"
}
echo "--- asiento descuadrado ---"
como_api <<'SQL'
BEGIN;
WITH t AS (
  INSERT INTO ledger_tx (payment_id, kind)
  SELECT id, 'refund' FROM payments WHERE status = 'succeeded' ORDER BY created_at DESC LIMIT 1
  RETURNING id)
INSERT INTO ledger_entries (tx_id, account_id, amount, currency)
SELECT t.id, v.account, v.amount, 'usd'
FROM t, (VALUES ('provider', -1000), ('merchant:1', 999)) AS v(account, amount);
COMMIT;
SQL
echo "--- borrar el ledger ---"
como_api -c "DELETE FROM ledger_entries"
echo "--- la suma de todo el ledger ---"
como_api -c "SELECT coalesce(sum(amount), 0) AS suma, count(*) AS lineas FROM ledger_entries"
