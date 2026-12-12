"""Локальный BI-сервер: JSON из сохранённой витрины и статический интерфейс."""
import errno
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from urllib.parse import parse_qs, urlsplit

import duckdb

from mart import ROOT, database_path


def dashboard_data(country, year):
    with duckdb.connect(str(database_path()), read_only=True) as db:
        cursor = db.execute("""
            select country_code, country_name, year, population, previous_population, change_people, change_pct
            from mart.population_year where (? = 'ALL' or country_code = ?) and year <= ?
            order by year, country_code
        """, [country, country, year])
        names = [col[0] for col in cursor.description]
        trend = [dict(zip(names, row)) for row in cursor.fetchall()]
    comparison = [r for r in trend if r["year"] == year]
    return {"trend": trend, "comparison": comparison,
            "kpi": sum(r["population"] for r in comparison) if comparison else None}


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        parts = urlsplit(self.path)
        if parts.path != "/api/population":
            return super().do_GET()
        params = parse_qs(parts.query)
        country = params.get("country", ["ALL"])[0]
        try:
            year = int(params.get("year", ["2024"])[0])
            if country not in {"ALL", "BRA", "CHN", "IND"} or not 2015 <= year <= 2024:
                raise ValueError
        except ValueError:
            self.send_error(400, "Invalid country or year")
            return
        try:
            body = json.dumps(dashboard_data(country, year)).encode()
        except duckdb.Error:
            self.send_error(503, "Warehouse unavailable")
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(os.environ.get("BI_PORT", "18090"))
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=ROOT / "web"))
    except OSError as error:
        if error.errno == errno.EADDRINUSE:
            raise SystemExit(f"Порт {port} занят. Выберите другой порт в BI_PORT.") from None
        raise
    with server:
        print(f"http://localhost:{server.server_port}", flush=True)
        server.serve_forever()
