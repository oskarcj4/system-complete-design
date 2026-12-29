# Lo común de las cuatro fallas. Se carga con: source "$(dirname "$0")/lib.sh"
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG="$PWD/cluster/kube/kubeconfig.yaml"

redis_cli() { kubectl -n chat exec deploy/redis -- redis-cli "$@"; }
psql_q()    { kubectl -n chat exec deploy/postgres -- psql -U app -d app -c "$1"; }
pod_de()    { redis_cli GET "sess:$1" | cut -d'|' -f2; }
pausa()     { read -rp ">> $1 (Enter para seguir) "; }
