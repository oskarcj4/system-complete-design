# Lo comparten los demás scripts. Necesitan bash, curl y jq.
set -euo pipefail

BASE=${BASE:-http://localhost:8080}
MODELO=${MODELO:-qwen2.5:0.5b-instruct-q4_K_M}

# generar <modelo> <prompt> <maxTokens> [sinCache]
generar() {
  jq -n --arg m "$1" --arg p "$2" --argjson n "$3" --argjson s "${4:-true}" \
    '{modelo: $m, prompt: $p, maxTokens: $n, sinCache: $s}' |
    curl -sS -H 'Content-Type: application/json' --data-binary @- "$BASE/api/generar"
}

# fila: una línea con las columnas que se comparan.
fila() {
  jq -r 'if .tipo then "fallo \(.tipo): \(.detail)" else
    "ttft=\(.ttftMs)ms total=\(.totalMs)ms carga=\(.cargaMs)ms prompt=\(.tokensPrompt)tok prefill=\(.prefillMs)ms salida=\(.tokensSalida)tok decode=\(.decodeMs)ms tok/s=\(.tokensPorSegundo)" end'
}

# parrafos <n>: un prompt largo, el mismo texto n veces y una pregunta al final.
parrafos() {
  local texto='El balanceador reparte las peticiones entre varias réplicas y deja de enviar a las que fallan. '
  local todo=''
  for _ in $(seq "$1"); do todo+="$texto"; done
  printf '%s\nResume lo anterior en una frase.' "$todo"
}
