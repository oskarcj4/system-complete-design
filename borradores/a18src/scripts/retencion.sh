#!/usr/bin/env bash
# Un topic aparte con retención de 10 s: el offset más viejo disponible avanza solo.
set -euo pipefail
source "$(dirname "$0")/lib.sh"

producir() {
  docker compose exec -T kafka /opt/kafka/bin/kafka-console-producer.sh \
    --bootstrap-server localhost:19092 --topic retencion
}

kafka kafka-topics.sh --create --if-not-exists --topic retencion --partitions 1 --replication-factor 1 \
  --config retention.ms=10000 --config segment.ms=5000
seq 1 100 | producir
echo "Antes (topic:particion:offset): el más viejo y el final"
kafka kafka-get-offsets.sh --topic retencion --time -2
kafka kafka-get-offsets.sh --topic retencion --time -1
sleep 15
# Un mensaje nuevo cierra el segmento viejo, que ya se puede borrar.
echo nuevo | producir
sleep 15
echo "Después"
kafka kafka-get-offsets.sh --topic retencion --time -2
kafka kafka-get-offsets.sh --topic retencion --time -1
