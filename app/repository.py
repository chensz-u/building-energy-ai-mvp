"""Bound PostgreSQL queries. Keep the three tools in a diagnosis on the same snapshot."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date
from typing import Any, Iterator

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from app.time_utils import as_utc_datetime
from app.tools import anomaly_result, correlation_result, coverage, reading, require_readings, trend_result


TREND = """
    SELECT (observed_at AT TIME ZONE 'UTC')::date AS day,
           sum(energy_kwh) AS kwh, count(*) AS n,
           min(observed_at) AS first_at, max(observed_at) AS last_at
    FROM energy_readings WHERE {scope}
    GROUP BY 1 ORDER BY 1
"""

# Carry the statistics through the LEFT JOIN even when no reading exceeds the threshold.
ANOMALIES = """
    WITH readings AS MATERIALIZED (
        SELECT observed_at, energy_kwh FROM energy_readings WHERE {scope}
    ), stats AS (
        SELECT count(*) AS n, min(observed_at) AS first_at, max(observed_at) AS last_at,
               avg(energy_kwh) AS baseline,
               avg(energy_kwh) + greatest(1, 1.5 * stddev_pop(energy_kwh)) AS threshold
        FROM readings
    )
    SELECT stats.*, readings.observed_at, readings.energy_kwh
    FROM stats LEFT JOIN readings ON readings.energy_kwh > stats.threshold
    ORDER BY readings.observed_at
"""

WEATHER = """
    SELECT count(*) AS n, min(observed_at) AS first_at, max(observed_at) AS last_at,
           corr(energy_kwh, temperature_c) AS correlation,
           min(temperature_c) AS low_t, max(temperature_c) AS high_t,
           min(energy_kwh) AS low_e, max(energy_kwh) AS high_e
    FROM energy_readings WHERE {scope}
"""

COVERAGE = """
    SELECT count(*) AS n, min(observed_at) AS first_at, max(observed_at) AS last_at
    FROM energy_readings WHERE {scope}
"""


class PostgresEnergyRepository:
    def __init__(self, connection: psycopg.Connection, start: str | None = None, end: str | None = None):
        self.connection = connection
        self.start = as_utc_datetime(start) if start else None
        self.end = as_utc_datetime(end) if end else None

    def between(self, start: str | None, end: str | None) -> PostgresEnergyRepository:
        return PostgresEnergyRepository(self.connection, start, end)

    def statement(self, template: str, building_id: str) -> tuple[sql.Composed, list[Any]]:
        conditions = []
        params = []
        for clause, value in (
            ("building_id = %s", building_id), ("observed_at >= %s", self.start), ("observed_at <= %s", self.end),
        ):
            if value is not None:
                conditions.append(sql.SQL(clause))
                params.append(value)
        scope = sql.SQL(" AND ").join(conditions) if conditions else sql.SQL("TRUE")
        return sql.SQL(template).format(scope=scope), params

    def _query(self, template: str, building_id: str) -> list[dict[str, Any]]:
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(*self.statement(template, building_id))
            return cursor.fetchall()

    def has_building(self, building_id: str) -> bool:
        return bool(self._query("SELECT 1 FROM energy_readings WHERE {scope} LIMIT 1", building_id))

    def readings_on(self, building_id: str, day: date) -> list[dict[str, Any]]:
        window = self.between(f"{day}T00:00:00Z", f"{day}T23:59:59.999999Z")
        rows = window._query(
            """SELECT observed_at AS timestamp, energy_kwh, temperature_c
               FROM energy_readings WHERE {scope} ORDER BY observed_at""",
            building_id,
        )
        return [reading(row) for row in rows]

    def coverage(self, building_id: str) -> dict[str, Any]:
        return _scope(self._query(COVERAGE, building_id)[0])

    def energy_trend(self, building_id: str) -> dict[str, Any]:
        return trend_result(building_id, self._query(TREND, building_id))

    def locate_anomalies(self, building_id: str) -> dict[str, Any]:
        rows = self._query(ANOMALIES, building_id)
        stats = rows[0]
        require_readings(building_id, stats["n"])
        return anomaly_result(
            building_id, _scope(stats), stats["baseline"], stats["threshold"],
            ((row["observed_at"], row["energy_kwh"]) for row in rows if row["observed_at"] is not None),
        )

    def weather_energy_correlation(self, building_id: str) -> dict[str, Any]:
        row = self._query(WEATHER, building_id)[0]
        return correlation_result(
            building_id, _scope(row), row["correlation"], (row["low_t"], row["high_t"]), (row["low_e"], row["high_e"]),
        )


def _scope(row: dict[str, Any]) -> dict[str, Any]:
    return coverage(row["n"], row["first_at"], row["last_at"])


@contextmanager
def read_snapshot(connection: psycopg.Connection) -> Iterator[PostgresEnergyRepository]:
    with connection.transaction():
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        yield PostgresEnergyRepository(connection)


@contextmanager
def database_tools(database_url: str) -> Iterator[PostgresEnergyRepository]:
    with psycopg.connect(database_url) as connection, read_snapshot(connection) as tools:
        yield tools
