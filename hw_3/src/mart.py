"""Обновление витрины по полному снимку ODS."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def database_path():
    return ROOT / os.environ.get("MART_PATH", "var/population.duckdb")


def validate(connection):
    rows = connection.execute("""
        select country_code, country_name, year, population, previous_population,
               change_people, change_pct from mart.population_year order by country_code, year
    """).fetchall()
    detail = connection.execute("select country_code, year, country_name, population from source_rows").fetchall()
    source = {(code, year): (name, value) for code, year, name, value in detail}
    keys = {(r[0], r[2]) for r in rows}
    if keys != source.keys() or len(keys) != len(rows) or not keys:
        raise ValueError("Ключи витрины расходятся с ODS или не уникальны.")
    for code, name, year, population, base, change, rate in rows:
        prior = source.get((code, year - 1))
        expected_base = prior[1] if prior else None
        expected_change = population - expected_base if prior else None
        expected_rate = (population / expected_base - 1) * 100 if expected_base else None
        rate_ok = rate is None if expected_rate is None else (
            rate is not None and math.isclose(rate, expected_rate, abs_tol=1e-10)
        )
        if (not name or (name, population) != source[code, year]
                or (base, change) != (expected_base, expected_change) or not rate_ok):
            raise ValueError(f"Ошибка сверки с деталями ODS для {code}/{year}.")
    return rows


def refresh(snapshot, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as connection:
        connection.begin()
        connection.execute((ROOT / "sql/schema.sql").read_text())
        connection.execute("""
            create temp table source_rows (
                country_code varchar not null check (country_code in ('BRA','CHN','IND')),
                country_name varchar not null check (trim(country_name) <> ''),
                year smallint not null check (year between 2015 and 2024),
                population bigint not null check (population >= 0),
                primary key (country_code, year)
            )
        """)
        connection.execute("""
            insert into source_rows
            select country_code, country_name, year, population
            from read_csv(?, header=true, all_varchar=true)
        """, [str(snapshot)])
        connection.execute((ROOT / "sql/refresh.sql").read_text())
        rows = validate(connection)
        changed = connection.execute("select count(*) from changed").fetchone()[0]
        written = connection.execute("""
            select count(*) from affected a join source_rows s using (country_code, year)
        """).fetchone()[0]
        connection.commit()
    return {
        "snapshot": snapshot.name, "rows": len(rows), "unique_keys": len(rows),
        "changed_keys": changed, "written_rows": written,
        "sha256": hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
        "checks": ["unique_required_and_coverage", "reconcile_with_ods"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", choices=("a", "b"))
    print(json.dumps(refresh(ROOT / f"data/ods_{parser.parse_args().snapshot}.csv", database_path()), indent=2))
