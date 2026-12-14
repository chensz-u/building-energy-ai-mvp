"""Compare three daily-trend read paths in a session-local PostgreSQL table."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from platform import python_version
from statistics import median
import sys
from time import perf_counter

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.repository import ANOMALIES, TREND, WEATHER, PostgresEnergyRepository
from app.sample_data import load_public_sample
from app.tools import EnergyAnalysisTools


BUILDING = "Panther_education_Misty"
# The unfiltered read in 990ffd1. Use the same CSV calculator in both Python controls.
COLUMNS = "SELECT observed_at AS timestamp, building_id, energy_kwh, temperature_c FROM energy_readings"
ALL_ROWS = COLUMNS + " ORDER BY observed_at"
FILTERED = COLUMNS + " WHERE building_id = %s ORDER BY observed_at"


def prepare(db, buildings):
    # No permanent objects, even when a real energy_readings table already exists.
    db.execute("SET search_path TO pg_temp")
    schema = (ROOT / "sql/schema.sql").read_text(encoding="utf-8")
    db.execute(schema.replace("CREATE TABLE IF NOT EXISTS", "CREATE TEMP TABLE"))
    with db.cursor().copy("COPY pg_temp.energy_readings FROM STDIN") as stream:
        for row in load_public_sample():
            stream.write_row((row["timestamp"], row["building_id"], row["energy_kwh"], row["temperature_c"]))
    db.execute(
        """INSERT INTO pg_temp.energy_readings
           SELECT observed_at, 'bench-' || n, energy_kwh, temperature_c
           FROM pg_temp.energy_readings CROSS JOIN generate_series(1, %s) AS n""",
        (buildings - 1,),
    )
    db.execute("ANALYZE pg_temp.energy_readings")
    return db.execute("SELECT count(*) FROM pg_temp.energy_readings").fetchone()[0]


def explain(db, statement, params):
    with db.cursor() as cursor:
        query = sql.SQL(statement) if isinstance(statement, str) else statement
        cursor.execute(sql.SQL("EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) ") + query, params)
        root = cursor.fetchone()[0][0]["Plan"]

    def nodes(plan):
        yield plan
        for child in plan.get("Plans", []):
            yield from nodes(child)

    return {
        "returned_rows": root["Actual Rows"],
        "table_blocks": root["Local Hit Blocks"] + root["Local Read Blocks"],
        "nodes": [
            {key: node[key] for key in ("Node Type", "Index Name", "Index Cond", "Actual Rows", "Actual Loops") if key in node}
            for node in nodes(root)
        ],
    }


def benchmark(db, buildings: int, repeats: int):
    rows = prepare(db, buildings)
    repository = PostgresEnergyRepository(db)

    def python_trend(query, params):
        with db.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, params)
            return EnergyAnalysisTools(cursor.fetchall()).energy_trend(BUILDING)

    paths = {
        "full_table_python": lambda: python_trend(ALL_ROWS, ()),
        "building_python": lambda: python_trend(FILTERED, (BUILDING,)),
        "building_sql": lambda: repository.energy_trend(BUILDING),
    }
    times = {key: [] for key in paths}
    reference = None
    for iteration in range(repeats + 1):
        order = list(paths)
        if iteration % 2:
            order.reverse()
        for key in order:
            start = perf_counter()
            result = paths[key]()
            elapsed = (perf_counter() - start) * 1000
            if reference is None:
                reference = result
            if result != reference:
                raise RuntimeError(f"{key} returned a different daily trend")
            if iteration:
                times[key].append(round(elapsed, 3))

    plans = {
        "full_table_python": explain(db, ALL_ROWS, ()),
        "building_python": explain(db, FILTERED, (BUILDING,)),
        "building_sql": explain(db, *repository.statement(TREND, BUILDING)),
        "anomalies_sql": explain(db, *repository.statement(ANOMALIES, BUILDING)),
        "weather_sql": explain(db, *repository.statement(WEATHER, BUILDING)),
    }
    bounded = repository.between("2016-01-17T23:00:00Z", "2016-01-18T01:00:00Z")
    plans["three_hour_trend"] = explain(db, *bounded.statement(TREND, BUILDING))
    return {
        "postgres": db.execute("SHOW server_version").fetchone()[0],
        "python": python_version(), "platform": sys.platform, "psycopg": psycopg.__version__,
        "buildings": buildings, "copied_buildings": buildings - 1, "rows": rows,
        "sample_count": reference["evidence"]["sample_count"], "days": len(reference["points"]),
        "repeats": repeats, "warmups": 1, "results_equal": True,
        "median_ms": {key: round(median(values), 3) for key, values in times.items()},
        "timings_ms": times, "plans": plans,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--buildings", type=int, default=100)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.buildings < 1 or args.repeats < 1:
        parser.error("--buildings and --repeats must be positive")
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        print(json.dumps(benchmark(connection, args.buildings, args.repeats), indent=2))
