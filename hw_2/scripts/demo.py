"""Проверка четырёх DagRun на отдельном пустом хранилище."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run_dag(batch, result_path):
    import pendulum
    from airflow.models.dagbag import DagBag

    bag = DagBag(dag_folder=str(ROOT / "dags"), include_examples=False)
    if bag.import_errors:
        raise RuntimeError(bag.import_errors)
    dag = bag.dags["world_bank_population"]
    run = dag.test(execution_date=pendulum.now("UTC"), run_conf={"batch_id": batch})
    states = {ti.task_id: ti.state for ti in run.get_task_instances()}
    result = {"batch": batch, "run_id": run.run_id, "state": run.state, "tasks": states,
              "edges": sorted([task.task_id, child] for task in dag.tasks for child in task.downstream_task_ids)}
    Path(result_path).write_text(json.dumps(result, indent=2) + "\n")


def demonstrate():
    base = Path(os.environ["WAREHOUSE_PATH"]).resolve().parent
    base.mkdir(parents=True, exist_ok=True)
    workspace = Path(tempfile.mkdtemp(prefix="population-demo-", dir=base))
    project_env = {**os.environ, "WAREHOUSE_PATH": str(workspace / "population.duckdb"),
                   "DBT_TARGET_PATH": str(workspace / "target"), "DBT_LOG_PATH": str(workspace / "logs")}
    out = Path(os.environ.get("DEMO_EVIDENCE_DIR", ROOT / "evidence/latest"))
    out.mkdir(parents=True, exist_ok=True)
    python = Path(project_env["DBT_BIN_DIR"]) / "python"
    summary = []
    for label, batch, counts in [("01_a","a",(26,26,26)), ("02_b","b",(55,29,31)),
                                 ("03_b_repeat","b",(55,29,31)), ("04_bad","bad",(85,29,31))]:
        print(f"Airflow: {label}", flush=True)
        record = out / f"{label}.json"
        log = out / f"{label}.log"
        with log.open("w") as stream:
            proc = subprocess.run([sys.executable, __file__, batch, str(record)],
                                  env=project_env, stdout=stream, stderr=subprocess.STDOUT)
        if proc.returncode:
            raise RuntimeError(f"Ошибка запуска DAG, см. {log}")
        run = json.loads(record.read_text())
        stats = json.loads(subprocess.check_output([python, ROOT / "src/warehouse.py", "report"], env=project_env))
        run.update(stats)
        expected = "failed" if batch == "bad" else "success"
        if run["state"] != expected or (run["raw_rows"], run["current_rows"], run["versions"]) != counts:
            raise RuntimeError(f"Неожиданный результат {run}. Подробности: {log}")
        if run["current_rows"] != run["unique_keys"] or run["applied"] != (["a"] if batch == "a" else ["a","b"]):
            raise RuntimeError("Нарушена уникальность или неверен список применённых пакетов.")
        if label in ("03_b_repeat","04_bad") and run["history_sha256"] != summary[-1]["history_sha256"]:
            raise RuntimeError("История изменилась при повторе или отклонении пакета.")
        if batch == "bad" and (run["tasks"]["check_input"] != "failed" or run["tasks"]["apply_scd2"] != "upstream_failed"):
            raise RuntimeError(f"Пакет должен быть отклонён проверкой качества. Подробности: {log}")
        print(f"  {run['state']} | RAW {run['raw_rows']} | ODS {run['current_rows']} | версии {run['versions']}", flush=True)
        summary.append(run)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (base / "latest_demo.txt").write_text(project_env["WAREHOUSE_PATH"])
    print("Четыре сценария подтверждены. Логи и результаты: evidence/latest/")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        run_dag(sys.argv[1], sys.argv[2])
    else:
        demonstrate()
