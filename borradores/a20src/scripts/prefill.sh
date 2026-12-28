#!/usr/bin/env bash
# Prefill contra decode: el mismo modelo con prompts de largo creciente y siempre 32 tokens de salida.
source "$(dirname "$0")/lib.sh"
generar "$MODELO" "Hola" 1 >/dev/null   # deja el modelo cargado
for n in 1 10 40 80; do
  printf 'parrafos=%-3s ' "$n"
  generar "$MODELO" "$(parrafos "$n")" 32 | fila
done
echo "Con el caché a favor (sinCache=false), dos veces el mismo prompt:"
for i in 1 2; do
  printf 'pasada %s     ' "$i"
  generar "$MODELO" "$(parrafos 40)" 32 false | fila
done
