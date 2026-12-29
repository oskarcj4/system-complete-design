#!/usr/bin/env bash
# Compila, construye la imagen, la sube al registro local y aplica los manifiestos.
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG="$PWD/cluster/kube/kubeconfig.yaml"

mvn -q -DskipTests package
docker compose -f cluster/compose.yaml up -d --wait
docker build -t localhost:5000/chat:1 .
docker push localhost:5000/chat:1

kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/datos.yaml
kubectl -n chat rollout status deploy/postgres --timeout=180s
kubectl apply -f k8s/app.yaml
# Los CRD de Gateway API los instala Traefik al arrancar: puede tardar un poco.
kubectl wait --for=condition=Established crd/gateways.gateway.networking.k8s.io --timeout=180s
kubectl apply -f k8s/gateway.yaml
kubectl -n chat rollout status deploy/chat --timeout=300s
kubectl -n chat get pods -o wide
