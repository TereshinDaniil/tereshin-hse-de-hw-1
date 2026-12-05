"""Команды отдельных задач DAG и чтение результатов из DuckDB."""
import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
import duckdb


ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "sample_data/catalog.json").read_text())


def sql(name):
    return (ROOT / "sql" / name).read_text()


def stage(db, batch):
    stamp = datetime.fromisoformat(CATALOG[batch])
    data = (ROOT / "sample_data" / f"{batch}.json").read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    rows = json.loads(data)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Ожидался непустой снимок наблюдений.")
    db.execute(sql("init.sql"))
    existing = db.execute("select sha256, observed_at from raw.batches where batch_id=?", [batch]).fetchone()
    if existing is not None:
        if existing != (digest, stamp):
            raise ValueError(f"Изменились байты или дата уже принятого пакета {batch}.")
        print(f"RAW repeat batch={batch} rows={len(rows)} sha256={digest}")
        return
    db.execute("insert into raw.batches values (?, ?, ?, ?, false)", [batch, stamp, digest, len(rows)])
    db.executemany("insert into raw.observations values (?, ?, ?)",
                   [(batch, n, json.dumps(obj, ensure_ascii=False)) for n, obj in enumerate(rows, 1)])
    print(f"RAW batch={batch} rows={len(rows)} sha256={digest}")


def apply(db, batch):
    stamp, applied = db.execute("select observed_at, applied from raw.batches where batch_id=?", [batch]).fetchone()
    if applied:
        print(f"ODS repeat batch={batch} insert=0 update=0 delete=0")
        return
    watermark = db.execute("select max(observed_at) from raw.batches where applied").fetchone()[0]
    if watermark is not None and stamp <= watermark:
        raise ValueError("Новый снимок старше уже применённого. Требуется воспроизведение истории по времени снимков.")
    db.execute(sql("changes.sql"), [batch])
    db.execute(sql("delta.sql"))
    counts = dict(db.execute("select action, count(*) from delta group by action").fetchall())
    db.execute("""
        update ods.population_history h set valid_to=?
        from delta d where h.country_code=d.country_code and h.year=d.year
          and h.valid_to is null and d.action in ('update','delete')
    """, [stamp])
    db.execute("""
        insert into ods.population_history
        select country_code, year, country_name, population, ?, null
        from delta where action in ('insert','update')
    """, [stamp])
    verify(db, batch)
    db.execute("update raw.batches set applied=true where batch_id=?", [batch])
    print(f"ODS batch={batch} insert={counts.get('insert',0)} update={counts.get('update',0)} delete={counts.get('delete',0)}")


def verify(db, batch):
    stamp = datetime.fromisoformat(CATALOG[batch])
    overlaps = db.execute(sql("verify_history.sql")).fetchall()
    
    # Сравнение на дату пакета работает и при повторе A после уже применённого B
    difference = db.execute("""
        with expected as (
            select country_code, year, country_name, population from ods.typed_population where batch_id=?
        ), actual as (
            select country_code, year, country_name, population from ods.population_history
            where valid_from <= ? and (valid_to is null or valid_to > ?)
        )
        select * from ((select * from actual except all select * from expected)
                       union all (select * from expected except all select * from actual))
    """, [batch, stamp, stamp]).fetchall()
    if overlaps or difference:
        raise ValueError(f"Нарушена история: пересечений {len(overlaps)}, расхождений {len(difference)}.")
    print(f"AUDIT batch={batch} overlapping_intervals=0 snapshot_differences=0")


def report(db):
    history = db.execute("""
        select country_code, year, country_name, population, valid_from, valid_to
        from ods.population_history order by country_code, year, valid_from
    """).fetchall()
    counts = db.execute("""
        select (select count(*) from raw.observations), count(*),
               count(distinct (country_code, year)) from ods.population_current
    """).fetchone()
    return {
        "raw_rows": counts[0], "current_rows": counts[1], "unique_keys": counts[2],
        "versions": len(history), "history_sha256": hashlib.sha256(
            json.dumps(history, default=str, ensure_ascii=False).encode()).hexdigest(),
        "applied": [r[0] for r in db.execute("select batch_id from raw.batches where applied order by observed_at").fetchall()],
        "BRA_2015": [row[3:] for row in history if row[:2] == ("BRA", 2015)],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["stage", "apply", "verify", "report", "query"])
    parser.add_argument("argument", nargs="?")
    args = parser.parse_args()
    if args.action in ("stage", "apply", "verify") and args.argument not in CATALOG:
        parser.error("Укажите пакет из sample_data/catalog.json.")
    path = Path(os.environ["WAREHOUSE_PATH"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path), read_only=args.action in ("verify", "report", "query")) as db:
        db.execute("set timezone='UTC'")
        if args.action == "report":
            print(json.dumps(report(db), default=str, ensure_ascii=False))
        elif args.action == "query":
            print(db.sql(args.argument))
        else:
            db.begin()
            {"stage": stage, "apply": apply, "verify": verify}[args.action](db, args.argument)
            db.commit()


if __name__ == "__main__":
    main()
