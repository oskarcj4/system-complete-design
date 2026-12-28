#!/usr/bin/env bash
# Falla 1: muere sin aviso el pod donde está beto. Antes: abre "java scripts/Cliente.java beto".
source "$(dirname "$0")/lib.sh"

pod="$(pod_de beto)"
echo "beto está en: $pod"
pausa "Se va a matar ese pod sin darle tiempo a limpiar"
kubectl -n chat delete pod "$pod" --grace-period=0 --force
echo "registro ahora:"; redis_cli GET sess:beto; redis_cli TTL sess:beto
pausa "Envía algo a beto desde otra terminal y mira cómo llega cuando reconecte"
psql_q "SELECT seq, sender, body, delivered_at IS NOT NULL AS entregado FROM messages
        WHERE recipient = 'beto' ORDER BY seq DESC LIMIT 5"
