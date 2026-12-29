#!/usr/bin/env bash
# Falla 2: el registro dice que carla está en un pod que no existe. Antes: carla NO debe estar conectada.
source "$(dirname "$0")/lib.sh"

redis_cli SET sess:carla "0|chat-fantasma" EX 90
echo "registro: $(redis_cli GET sess:carla)"
pausa "Con ana conectada, escribe en su terminal: carla: estás?"
echo "registro después del envío: [$(redis_cli GET sess:carla)]"
kubectl -n chat logs -l app=chat --tail=200 | grep "entrada vieja" || echo "(sin líneas todavía)"
psql_q "SELECT seq, sender, body, delivered_at FROM messages WHERE recipient = 'carla' ORDER BY seq"
