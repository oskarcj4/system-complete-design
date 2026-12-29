# Se carga con "source". En Git Bash, sin esta variable las rutas /opt/kafka/... se convierten a rutas de Windows.
export MSYS_NO_PATHCONV=1
API=${API:-http://localhost:8080}

kafka() {  # kafka kafka-topics.sh --describe ...
  local tool=$1; shift
  docker compose exec -T kafka "/opt/kafka/bin/$tool" --bootstrap-server localhost:19092 "$@"
}

sql() {
  docker compose exec -T postgres psql -U app -d app -c "$1"
}
