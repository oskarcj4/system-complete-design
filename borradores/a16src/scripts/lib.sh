# Lo comparten los demás scripts: carga .env y fija la URL de la api.
cd "$(dirname "$0")/.." || exit 1
set -a; . ./.env; set +a
API=${API:-http://localhost:8080}
