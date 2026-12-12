"""Сверка ответа BI с прямым SQL и, при наличии, с показаниями браузера."""
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import urlopen

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mart import ROOT, database_path


def browser_kpi(text):
    digits = re.sub(r"\D", "", text)
    return int(digits) if digits else None


port = int(os.environ.get("BI_PORT", "18090"))
with duckdb.connect(str(database_path()), read_only=True) as db:
    for observed in json.loads((ROOT / "evidence/browser.json").read_text()):
        country, year = observed["country"], observed["year"]
        with urlopen(f"http://127.0.0.1:{port}/api/population?country={country}&year={year}", timeout=5) as response:
            data = json.load(response)
        count, kpi = db.execute("""
            select count(*), sum(population) from mart.population_year
            where year=? and (?='ALL' or country_code=?)
        """, [year, country, country]).fetchone()
        assert kpi == data["kpi"] == browser_kpi(observed["kpi"])
        assert count == len(data["comparison"])
        assert len(data["trend"]) == observed["points"]
        print(json.dumps({"country": country, "year": year, "sql": kpi, "api": data["kpi"],
                          "browser": observed["kpi"], "rows": count, "points": observed["points"]},
                         ensure_ascii=False))
