#!/usr/bin/env bash
# Lee un topic desde el principio, sin grupo fijo. Uso: bash scripts/ver.sh [topic]
set -euo pipefail
source "$(dirname "$0")/lib.sh"
kafka kafka-console-consumer.sh --topic "${1:-cobros}" --from-beginning --timeout-ms 5000 \
  --formatter-property print.partition=true --formatter-property print.offset=true \
  --formatter-property print.key=true --formatter-property print.headers=true
