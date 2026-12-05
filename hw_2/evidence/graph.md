# Граф выполненного DAG

Пакет `b`, запуск `manual__2026-12-05T08:16:09.346603+00:00`. Связи и статусы взяты из Airflow

```mermaid
flowchart TD
  stage_snapshot["stage_snapshot · success"]
  build_dbt_models["build_dbt_models · success"]
  check_input["check_input · success"]
  apply_scd2["apply_scd2 · success"]
  check_history["check_history · success"]
  apply_scd2 --> check_history
  build_dbt_models --> check_input
  check_input --> apply_scd2
  stage_snapshot --> build_dbt_models
```
