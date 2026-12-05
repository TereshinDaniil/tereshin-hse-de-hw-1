#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose build airflow
mkdir -p evidence/latest
status=0
docker compose run --rm --no-deps -T airflow bash -ec 'airflow db migrate && python /project/scripts/demo.py' || status=$?
docker compose run --rm --no-deps -T --entrypoint tar airflow \
  -C /opt/airflow/demo-evidence -cf - . | tar -xf - -C evidence/latest
exit "$status"
