#!/usr/bin/env bash
# Un prompt de dígitos: la estimación de 4 caracteres por token se queda corta
# y la generación cuesta más que lo reservado.
. "$(dirname "$0")/lib.sh"

digits=$(printf '7319046258%.0s' $(seq 1 100))   # 1000 dígitos
bash "$(dirname "$0")/pedir.sh" gina "Suma estos digitos: $digits"
