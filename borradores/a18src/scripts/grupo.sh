#!/usr/bin/env bash
# Particiones, dueño, offset confirmado, final del log y lag de un grupo. Uso: bash scripts/grupo.sh [grupo]
set -euo pipefail
source "$(dirname "$0")/lib.sh"
kafka kafka-consumer-groups.sh --describe --group "${1:-cobranza}"
