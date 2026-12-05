"""Годовые оценки населения: приём снимка, dbt, контроль и ведение истории."""
import json
import os
from datetime import timedelta
from pathlib import Path
import subprocess
import pendulum
from airflow import DAG
from airflow.models.param import Param
from airflow.operators.python import PythonOperator


ROOT = Path(__file__).resolve().parents[1]
BATCHES = list(json.loads((ROOT / "sample_data/catalog.json").read_text()))


def run_step(step, params):
    batch = params["batch_id"]
    if batch not in BATCHES:
        raise ValueError(f"Неизвестный пакет {batch}")
    bin_dir = Path(os.environ["DBT_BIN_DIR"])
    if step in ("run", "test"):
        cmd = [bin_dir / "dbt", step, "--project-dir", ROOT / "dbt", "--profiles-dir", ROOT / "dbt",
               "--vars", json.dumps({"batch_id": batch})]
    else:
        cmd = [bin_dir / "python", ROOT / "src/warehouse.py", step, batch]
    subprocess.run(cmd, check=True)


with DAG(
    dag_id="world_bank_population",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=5)},
    params={"batch_id": Param("a", type="string", enum=BATCHES)},
    tags=["world-bank", "scd2"],
) as dag:
    def task(name, step, **options):
        return PythonOperator(task_id=name, python_callable=run_step, op_kwargs={"step": step}, **options)

    extract = task("stage_snapshot", "stage")
    models = task("build_dbt_models", "run")
    quality = task("check_input", "test", retries=0)
    load = task("apply_scd2", "apply")
    audit = task("check_history", "verify")
    extract >> models >> quality >> load >> audit
