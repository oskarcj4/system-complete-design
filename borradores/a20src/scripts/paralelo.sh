#!/usr/bin/env bash
# Reinicia Ollama con 1, 2 y 4 peticiones en paralelo y corre la misma carga de 4 usuarios con Gatling.
source "$(dirname "$0")/lib.sh"
cd "$(dirname "$0")/.."
for n in 1 2 4; do
  echo "=== OLLAMA_NUM_PARALLEL=$n"
  OLLAMA_NUM_PARALLEL=$n docker compose up -d --wait ollama banco
  generar "$MODELO" "Hola" 1 >/dev/null
  ./mvnw -f load/pom.xml gatling:test -Dusuarios=4 -Drondas=3
  docker compose exec ollama ollama ps
done
docker compose up -d --wait ollama banco
