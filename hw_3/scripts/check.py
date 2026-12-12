"""Проверка обновлений, удаления и повтора на чистой базе."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mart import ROOT, refresh


with TemporaryDirectory() as tmp:
    path = Path(tmp) / "verification.duckdb"
    stats = [refresh(ROOT / f"data/ods_{name}.csv", path) for name in ("a", "b", "b")]
    print(json.dumps(stats, indent=2))
    assert [(s["rows"], s["changed_keys"], s["written_rows"]) for s in stats] == [
        (26, 26, 26), (29, 6, 8), (29, 0, 0),
    ]
    assert stats[1]["sha256"] == stats[2]["sha256"]
    with duckdb.connect(str(path), read_only=True) as db:
        data = db.sql("""
            select * from mart.population_year
            where (country_code='BRA' and year in (2015,2016))
               or (country_code='CHN' and year in (2016,2017))
               or (country_code='IND' and year in (2018,2019))
            order by country_code, year
        """)
        print(data)
        assert db.sql("select previous_population from mart.population_year where country_code='CHN' and year=2017").fetchone() == (None,)
        assert db.sql("select previous_population from mart.population_year where country_code='BRA' and year=2016").fetchone() == (201676532,)
    bad = Path(tmp) / "duplicate.csv"
    original = (ROOT / "data/ods_b.csv").read_text().splitlines()
    bad.write_text("\n".join([*original, original[1]]) + "\n")
    try:
        refresh(bad, path)
    except duckdb.ConstraintException:
        print("Duplicate ODS key rejected")
    else:
        raise AssertionError("Duplicate ODS key accepted")
    assert refresh(ROOT / "data/ods_b.csv", path)["sha256"] == stats[2]["sha256"]
    print("All checks passed.")
