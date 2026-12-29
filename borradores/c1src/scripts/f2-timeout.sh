#!/usr/bin/env bash
# Falla 2: Stripe cobra y la respuesta se pierde. El reintento con la misma clave averigua qué pasó.
. "$(dirname "$0")/lib.sh"
CHAOS_LOSE_RESPONSE=true docker compose up -d --wait api
clave=$(nueva_clave)
echo "--- primer intento ---"
pagar "$clave" 4200
sql postgres "SELECT status, provider_id FROM payments ORDER BY created_at DESC LIMIT 1"
echo "--- mismo pago, misma clave ---"
pagar "$clave" 4200
sql postgres "SELECT status, provider_id FROM payments ORDER BY created_at DESC LIMIT 1"
docker compose up -d --wait api    # sin la variable: se apaga el caos
