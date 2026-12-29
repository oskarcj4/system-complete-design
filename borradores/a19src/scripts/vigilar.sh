#!/usr/bin/env bash
# Uso: bash scripts/vigilar.sh  (Ctrl+C para cortar)
# Pregunta la versión dos veces por segundo y muestra quién contesta.
while true; do
  hora=$(date +%H:%M:%S)
  salida=$(curl -s -m 2 -w ' %{http_code}' http://localhost:8080/api/version) || salida="sin respuesta"
  echo "$hora $salida"
  sleep 0.5
done
