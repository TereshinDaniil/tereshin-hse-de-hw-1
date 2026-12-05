#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose run --rm --no-deps airflow bash -ec '
  export WAREHOUSE_PATH="$(cat "$(dirname "$WAREHOUSE_PATH")/latest_demo.txt")"
  exec "$DBT_BIN_DIR/python" /project/src/warehouse.py query "$1"
' -- "${1:?Передайте SQL-запрос одним аргументом}"
