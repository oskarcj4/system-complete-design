#!/bin/bash
# Lo que comparten los demás scripts. Necesitan bash, curl y uuidgen o /proc (en Windows, Git Bash).
BASE=${BASE:-http://127.0.0.1:8021}

uuid() {
  if command -v uuidgen >/dev/null; then uuidgen; else cat /proc/sys/kernel/random/uuid; fi
}

new_conversation() {
  curl -sS -X POST "$BASE/api/conversations" | sed 's/.*"id":"\([^"]*\)".*/\1/'
}

# post <conversación> <clave> <texto> [opciones de curl...]
post() {
  local conv=$1 key=$2 text=$3
  shift 3
  curl -sS -N "$BASE/api/conversations/$conv/messages" \
    -H 'Content-Type: application/json' -H "Idempotency-Key: $key" \
    -d "{\"content\":\"$text\"}" "$@"
}

# estados <conversación>: lo que quedó guardado en la base
estados() {
  docker compose exec -T postgres psql -U chat -d chat -c \
    "SELECT id, role, status, length(content) AS largo, completion_tokens AS tokens
     FROM messages WHERE conversation_id = '$1' ORDER BY id"
}
