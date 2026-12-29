#!/usr/bin/env bash
# Falla 3: el ack del destinatario nunca llega. Antes: "java scripts/Cliente.java dani --sin-ack".
source "$(dirname "$0")/lib.sh"

pausa "Con ana conectada, escribe en su terminal: dani: hola. Mira la terminal de dani unos 15 segundos"
psql_q "SELECT seq, body, delivered_at FROM messages WHERE recipient = 'dani' ORDER BY seq"
pausa "Cierra el cliente de dani (Ctrl+C) y ábrelo sin --sin-ack"
psql_q "SELECT seq, body, delivered_at FROM messages WHERE recipient = 'dani' ORDER BY seq"
