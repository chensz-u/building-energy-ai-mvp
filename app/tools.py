"""Shared result formats and an offline implementation for the public CSV."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from math import sqrt
from statistics import mean, pstdev
from typing import Any, Iterable, Protocol

from app.time_utils import as_iso_z, as_utc_datetime


class InsufficientDataError(ValueError):
    """Raised when a requested calculation has too few usable observations."""


class NoReadingsError(ValueError):
    """No observations matched the requested building in the selected period."""


class AnalysisTools(Protocol):
    def between(self, start: str | None, end: str | None) -> AnalysisTools: ...
    def has_building(self, building_id: str) -> bool: ...
    def readings_on(self, building_id: str, day: date) -> list[dict[str, Any]]: ...
    def coverage(self, building_id: str) -> dict[str, Any]: ...
    def energy_trend(self, building_id: str) -> dict[str, Any]: ...
    def locate_anomalies(self, building_id: str) -> dict[str, Any]: ...
    def weather_energy_correlation(self, building_id: str) -> dict[str, Any]: ...


def reading(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "timestamp": as_iso_z(row["timestamp"]),
        "energy_kwh": float(row["energy_kwh"]),
        "temperature_c": float(row["temperature_c"]),
    }


def coverage(count: int, first: str | datetime | None, last: str | datetime | None) -> dict[str, Any]:
    return {
        "sample_count": count,
        "data_time_range": {"start": as_iso_z(first) if first else None, "end": as_iso_z(last) if last else None},
    }


def require_readings(building_id: str, count: int) -> None:
    if not count:
        raise NoReadingsError(f"No readings found for building_id={building_id}")


def trend_result(building_id: str, days: list[dict[str, Any]]) -> dict[str, Any]:
    require_readings(building_id, len(days))
    return {
        "building_id": building_id,
        "points": [
            {"date": str(day["day"]), "energy_kwh": float(round(day["kwh"], 2)), "sample_count": day["n"]}
            for day in days
        ],
        "evidence": {
            **coverage(sum(day["n"] for day in days), days[0]["first_at"], days[-1]["last_at"]),
            "total_energy_kwh": float(round(sum(day["kwh"] for day in days), 2)),
        },
    }


def anomaly_result(
    building_id: str,
    scope: dict[str, Any],
    baseline: Decimal,
    threshold: Decimal,
    hits: Iterable[tuple[str | datetime, Decimal]],
) -> dict[str, Any]:
    limit = round(float(threshold), 2)
    return {
        "building_id": building_id,
        "anomalies": [
            {"timestamp": as_iso_z(time), "energy_kwh": float(kwh), "threshold_kwh": limit}
            for time, kwh in hits
        ],
        "evidence": {**scope, "baseline_mean_kwh": round(float(baseline), 2), "threshold_kwh": limit},
    }


def correlation_result(
    building_id: str,
    scope: dict[str, Any],
    correlation: float | None,
    temperatures: tuple[float | Decimal, float | Decimal],
    energy: tuple[float | Decimal, float | Decimal],
) -> dict[str, Any]:
    require_readings(building_id, scope["sample_count"])
    if scope["sample_count"] < 2:
        raise InsufficientDataError("至少需要两条同时包含温度和能耗的读数，当前无法计算相关性。")
    if correlation is None:
        raise InsufficientDataError("温度或能耗没有变化，当前样本无法计算有意义的相关性。")
    return {
        "building_id": building_id,
        "pearson_correlation": round(correlation, 4),
        "evidence": {
            **scope,
            "temperature_range_c": list(map(float, temperatures)),
            "energy_range_kwh": list(map(float, energy)),
        },
    }


class EnergyAnalysisTools:
    def __init__(self, rows: Iterable[dict[str, Any]]):
        self.rows = [dict(row) for row in rows]

    def between(self, start: str | None, end: str | None) -> EnergyAnalysisTools:
        if not start and not end:
            return self
        lo = as_utc_datetime(start) if start else None
        hi = as_utc_datetime(end) if end else None
        return EnergyAnalysisTools(
            row for row in self.rows
            if (lo is None or as_utc_datetime(row["timestamp"]) >= lo)
            and (hi is None or as_utc_datetime(row["timestamp"]) <= hi)
        )

    def has_building(self, building_id: str) -> bool:
        return any(row["building_id"] == building_id for row in self.rows)

    def readings_on(self, building_id: str, day: date) -> list[dict[str, Any]]:
        rows = [
            reading(row) for row in self.rows
            if row["building_id"] == building_id and as_utc_datetime(row["timestamp"]).date() == day
        ]
        return sorted(rows, key=lambda row: as_utc_datetime(row["timestamp"]))

    def coverage(self, building_id: str) -> dict[str, Any]:
        return _scope([row for row in self.rows if row["building_id"] == building_id])

    def energy_trend(self, building_id: str) -> dict[str, Any]:
        buckets = defaultdict(list)
        for row in self._for_building(building_id):
            buckets[as_iso_z(row["timestamp"])[:10]].append(row)
        days = []
        for date, bucket in sorted(buckets.items()):
            dates = _scope(bucket)["data_time_range"]
            days.append({
                "day": date, "kwh": sum(Decimal(str(row["energy_kwh"])) for row in bucket),
                "n": len(bucket), "first_at": dates["start"], "last_at": dates["end"],
            })
        return trend_result(building_id, days)

    def locate_anomalies(self, building_id: str) -> dict[str, Any]:
        rows = self._for_building(building_id)
        values = [Decimal(str(row["energy_kwh"])) for row in rows]
        baseline = mean(values)
        threshold = baseline + max(Decimal(1), Decimal("1.5") * pstdev(values))
        return anomaly_result(
            building_id, _scope(rows), baseline, threshold,
            ((row["timestamp"], value) for row, value in zip(rows, values) if value > threshold),
        )

    def weather_energy_correlation(self, building_id: str) -> dict[str, Any]:
        rows = self._for_building(building_id)
        temperatures = [float(row["temperature_c"]) for row in rows]
        energy = [float(row["energy_kwh"]) for row in rows]
        mean_x, mean_y = mean(temperatures), mean(energy)
        xs = [value - mean_x for value in temperatures]
        ys = [value - mean_y for value in energy]
        denominator = sqrt(sum(x * x for x in xs) * sum(y * y for y in ys))
        correlation = sum(x * y for x, y in zip(xs, ys)) / denominator if denominator else None
        return correlation_result(
            building_id, _scope(rows), correlation, (min(temperatures), max(temperatures)), (min(energy), max(energy)),
        )

    def _for_building(self, building_id: str) -> list[dict[str, Any]]:
        rows = [row for row in self.rows if row["building_id"] == building_id]
        require_readings(building_id, len(rows))
        return rows


def _scope(rows: list[dict[str, Any]]) -> dict[str, Any]:
    times = [as_utc_datetime(row["timestamp"]) for row in rows]
    return coverage(len(rows), min(times, default=None), max(times, default=None))
