#!/bin/sh
# La réplica: la primera vez copia el primario entero; -R deja escrito cómo seguirlo (streaming replication).
set -e
if [ ! -s "$PGDATA/PG_VERSION" ]; then
  pg_basebackup -h postgres -U replicator -D "$PGDATA" -R -X stream
fi
exec postgres
