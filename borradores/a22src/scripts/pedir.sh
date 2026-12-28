#!/usr/bin/env bash
# Uso: scripts/pedir.sh ana "Explica qué es una cola"
# Envía, sigue la posición cada segundo y muestra lo reservado contra lo cobrado.
. "$(dirname "$0")/lib.sh"

user=${1:-ana}
prompt=${2:-Di hola en una frase}

echo "Saldo antes: $(saldo "$user")"
out=$(pedir "$user" "$prompt")
echo "$out"
id=$(echo "$out" | grep -oE '"id":"[^"]+"' | cut -d'"' -f4 || true)
[ -z "$id" ] && exit 1

while true; do
  job=$(ver "$user" "$id")
  echo "$job"
  echo "$job" | grep -qE '"state":"(queued|running)"' || break
  sleep 1
done
echo "Saldo después: $(saldo "$user")"
