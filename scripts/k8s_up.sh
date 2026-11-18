#!/usr/bin/env bash
# Local Kubernetes: kind cluster, client image, PostGIS StatefulSet, data copied in from the Compose database.
set -euo pipefail
set -a; source .env; set +a
kind get clusters | grep -q '^sgaccess$' || kind create cluster --name sgaccess
docker build -t sg-access-client:1.0 client
kind load docker-image sg-access-client:1.0 --name sgaccess
kubectl apply -f k8s/
kubectl rollout status statefulset/postgis --timeout=180s
kubectl rollout status deployment/client --timeout=120s
echo "Copying tables from the Compose database into the pod ..."
docker compose exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner \
  -t services -t buildings -t study_area -t hex_res8 -t hex_res9 -t units_access -t isochrone_union -t buffer_union \
  | kubectl exec -i postgis-0 -- psql -q -U gis -d sgaccess
echo "Done. Client:  kubectl port-forward svc/client 8081:80   then open http://localhost:8081/?mode=static"
echo "(?mode=static makes the client read the PMTiles file; the Compose server stack is not needed.)"
