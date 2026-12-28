#!/bin/sh
# Corre una sola vez, cuando el contenedor de postgres crea el volumen vacío.
# Un rol por proceso (los permisos los da la migración) y uno de replicación para la réplica.
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v api="$DB_API_PASSWORD" -v worker="$DB_WORKER_PASSWORD" \
  -v tienda="$DB_TIENDA_PASSWORD" -v repl="$REPL_PASSWORD" <<'EOSQL'
CREATE ROLE pasarela_api    LOGIN PASSWORD :'api';
CREATE ROLE pasarela_worker LOGIN PASSWORD :'worker';
CREATE ROLE pasarela_tienda LOGIN PASSWORD :'tienda';
CREATE ROLE replicator      LOGIN REPLICATION PASSWORD :'repl';
EOSQL
# Las conexiones de replicación tienen su propia línea en pg_hba: "all" no las incluye.
echo "host replication replicator all scram-sha-256" >> "$PGDATA/pg_hba.conf"
