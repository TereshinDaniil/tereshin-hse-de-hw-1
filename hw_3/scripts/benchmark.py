"""Одинаковые Parquet-файлы. Меняется только использование Hive-разделов."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import duckdb


import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from parquet import export


with TemporaryDirectory(prefix="population-benchmark-") as temp, duckdb.connect() as db:
    root = Path(temp)
    countries = 80
    db.execute("set threads=1")
    db.execute("create schema mart")
    db.execute("""
        create table mart.population_year as
        select printf('C%03d', i) as country_code, 1000 + n as year,
               1000000 + n * 350 + i as population
        from range(80) as countries(i) cross join range(1000) as years(n)
    """)
    export(db, root / "export")
    files = str(root / "export" / "*" / "*.parquet")
    plans = []
    results = []
    for mode in ("false", "true"):
        query = """
            select count(*), sum(population)
            from read_parquet(?, hive_partitioning=MODE)
            where country_code = 'C042' and year between 1915 and 1924
        """.replace("MODE", mode)
        results.append(db.execute(query, [files]).fetchone())
        plan = db.execute("EXPLAIN ANALYZE " + query, [files]).fetchone()[1]
        plan = plan.replace(str(root), "<TMP>")
        read = int(re.search(r"Total Files Read:\s*(\d+)", plan).group(1))
        plans.append(read)
        print(f"\nhive_partitioning={mode}, files_read={read}\n{plan}")
    if results[0] != results[1] or results[0][0] != 10 or plans != [countries, 1]:
        raise RuntimeError(f"Unexpected benchmark result: {results}, files {plans}")
    print(f"Equal results: rows={results[0][0]}, sum_population={results[0][1]}")
