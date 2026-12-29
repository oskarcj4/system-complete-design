#!/bin/sh
# psql dentro del contenedor de la base. Sin argumentos abre la consola; con ellos, los pasa a psql.
if [ "$#" -eq 0 ]; then
  docker compose exec postgres psql -U app -d app
else
  docker compose exec -T postgres psql -U app -d app "$@"
fi
