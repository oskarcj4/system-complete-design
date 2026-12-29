#!/bin/bash
# Corre una sola vez, cuando el volumen de datos está vacío. El dueño es "chat" (lo usa Flyway);
# "chat_app" es el rol de la aplicación: lee y escribe filas, pero no puede crear ni borrar tablas.
set -euo pipefail
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v pw="$CHAT_APP_PASSWORD" <<'SQL'
CREATE ROLE chat_app LOGIN PASSWORD :'pw';
GRANT CONNECT ON DATABASE chat TO chat_app;
GRANT USAGE ON SCHEMA public TO chat_app;
ALTER DEFAULT PRIVILEGES FOR ROLE chat IN SCHEMA public GRANT SELECT, INSERT, UPDATE ON TABLES TO chat_app;
ALTER DEFAULT PRIVILEGES FOR ROLE chat IN SCHEMA public GRANT USAGE ON SEQUENCES TO chat_app;
SQL
