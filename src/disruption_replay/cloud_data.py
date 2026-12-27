"""Move the prepared tables to BigQuery, and read one replay day back.

Run: python -m disruption_replay.cloud_data FOLDER     write the files that Terraform uploads
The app copies one day into a small DuckDB database, so the simulator code is the same as on a local computer.
"""
import json
import os
import sys
from datetime import date as Date
from datetime import timedelta
from pathlib import Path

import duckdb

from .days import CARRIER
from .ingest import DB

MAX_BYTES = 50 * 1024 ** 2      # BigQuery refuses any query that would bill more than this
TABLES = {
    "flights": {"flight_id": "BIGINT", "flight_date": "DATE", "carrier": "VARCHAR", "tail": "VARCHAR", "flight_number": "VARCHAR",
                "origin": "VARCHAR", "dest": "VARCHAR", "crs_dep_utc": "TIMESTAMP", "crs_arr_utc": "TIMESTAMP", "dep_utc": "TIMESTAMP",
                "arr_utc": "TIMESTAMP", "div_arr_delay": "DOUBLE", "cancelled": "BOOLEAN", "diverted": "BOOLEAN", "div_reached": "BOOLEAN"},
    "fleet": {"tail": "VARCHAR", "model_group": "VARCHAR"},
    "taf": {"hub": "VARCHAR", "issued_utc": "TIMESTAMP", "from_utc": "TIMESTAMP", "end_utc": "TIMESTAMP", "is_tempo": "BOOLEAN",
            "wx": "VARCHAR", "visibility": "DOUBLE", "gust": "DOUBLE"},
}
WHERE = {"flights": "flight_date = @day and carrier = @carrier", "fleet": "model_group is not null",
         "taf": "issued_utc >= cast(@first as datetime) and issued_utc < cast(@last as datetime)"}


def export(folder, db=DB):
    """Write one compressed CSV file for each table and return the row counts."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    con, counts = duckdb.connect(str(db), read_only=True), {}
    for name, columns in TABLES.items():
        order = "flight_id" if name == "flights" else ", ".join(columns)
        counts[name] = con.execute(f"copy (select {', '.join(columns)} from {name} order by {order}) to '{folder / name}.csv.gz' "
                                   "(header, compression gzip, timestampformat '%Y-%m-%d %H:%M:%S')").fetchone()[0]
    return counts


def query_settings(values):
    from google.cloud import bigquery
    kinds = {"day": "DATE"}
    return bigquery.QueryJobConfig(maximum_bytes_billed=MAX_BYTES, query_parameters=[
        bigquery.ScalarQueryParameter(k, kinds.get(k, "STRING"), v) for k, v in values.items()])


def bigquery_rows():
    """Return a function that runs one capped query and logs what it billed."""
    from google.cloud import bigquery
    client = bigquery.Client()

    def rows(sql, values):
        job = client.query(sql, job_config=query_settings({k: v for k, v in values.items() if f"@{k}" in sql}))
        found = [tuple(r.values()) for r in job.result(timeout=30)]
        print(json.dumps({"severity": "INFO", "message": "BigQuery query", "rows": len(found),
                          "bytes_billed": job.total_bytes_billed, "cached": job.cache_hit}), flush=True)
        return found
    return rows


def day_database(rows, day):
    """Copy the flights, aircraft types and forecasts of one service date into memory."""
    dataset, middle = os.environ.get("BIGQUERY_DATASET", "dataset"), Date.fromisoformat(day)
    # The last decision is at 02:00 UTC on the next date. A forecast is reissued at least every six hours.
    values = {"day": day, "carrier": CARRIER, "first": str(middle - timedelta(days=1)), "last": str(middle + timedelta(days=2))}
    con = duckdb.connect()
    con.execute("set timezone='UTC'")
    for name, columns in TABLES.items():
        con.execute(f"create table {name} ({', '.join(f'{c} {t}' for c, t in columns.items())})")
        found = rows(f"select {', '.join(columns)} from `{dataset}.{name}` where {WHERE[name]}", values)
        if found:
            con.executemany(f"insert into {name} values ({', '.join('?' * len(columns))})", found)
    return con


if __name__ == "__main__":
    print(json.dumps(export(sys.argv[1])))
