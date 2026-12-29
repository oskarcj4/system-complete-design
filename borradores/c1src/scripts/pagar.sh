#!/usr/bin/env bash
# Un pago. Uso: bash scripts/pagar.sh [centavos] [payment_method]
. "$(dirname "$0")/lib.sh"
pagar "$(nueva_clave)" "${1:-2500}" "${2:-pm_card_visa}"
