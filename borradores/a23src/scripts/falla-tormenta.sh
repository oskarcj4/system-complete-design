#!/usr/bin/env bash
# Falla 4: un reinicio con muchas conexiones abiertas.
# Antes: en otra terminal, "java scripts/Tormenta.java 900" (y después repite con --sin-jitter).
source "$(dirname "$0")/lib.sh"

pausa "Cuando diga abiertas=900, se hace un despliegue"
kubectl -n chat rollout restart deploy/chat
kubectl -n chat rollout status deploy/chat --timeout=300s
pausa "Ahora sin apagado ordenado: se borran todos los pods a la vez"
kubectl -n chat delete pod -l app=chat --grace-period=0 --force
kubectl -n chat rollout status deploy/chat --timeout=300s
