#!/bin/sh
# Corre una sola vez, cuando el contenedor de postgres crea el volumen vacío.
# Crea el rol de la api; los permisos (GRANT) los da la migración de Flyway.
# La contraseña llega como variable de psql (:'app'), no pegada en el SQL.
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v app="$DB_APP_PASSWORD" <<'EOSQL'
CREATE ROLE recetas_app LOGIN PASSWORD :'app';
EOSQL
