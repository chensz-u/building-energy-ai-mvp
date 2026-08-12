"""Produce a bounded, multi-tool diagnosis from normalized energy observations."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from app.models import DiagnosisRequest, DiagnosisResponse
from app.time_utils import as_iso_z, as_utc_datetime
from app.tools import EnergyAnalysisTools, InsufficientDataError


class EnergyDiagnosisService:
    """Call all three deterministic tools before writing a data-backed summary."""

    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows = rows

    def report(self, request: DiagnosisRequest) -> DiagnosisResponse:
        report_id = _report_id(request)
        coverage = _data_coverage(self.rows, request)
        if any(token in request.focus.lower() for token in ("预测", "成本", "电影", "股票")):
            return DiagnosisResponse(
                status="UNSUPPORTED_QUESTION", reportId=report_id,
                summary="当前 MVP 只对已有小样本做历史趋势、异常和天气关联分析，不能预测未来能耗或成本。",
                dataCoverage=coverage,
                unableToAnswerReason="focus_is_outside_available_historical_energy_tools",
            )
        rows = _filter_rows(self.rows, request)
        if not rows:
            return DiagnosisResponse(
                status="INSUFFICIENT_DATA", reportId=report_id,
                summary="请求时间范围内没有可用于诊断的公开子集读数。",
                dataCoverage=coverage,
                unableToAnswerReason="no_rows_in_requested_time_range",
            )
        tools = EnergyAnalysisTools(rows)
        arguments = {"building_id": request.building_id, "start_time": request.start_time, "end_time": request.end_time}
        try:
            trend = tools.energy_trend(request.building_id)
            anomalies = tools.locate_anomalies(request.building_id)
            weather = tools.weather_energy_correlation(request.building_id)
        except InsufficientDataError as error:
            return DiagnosisResponse(
                status="INSUFFICIENT_DATA", reportId=report_id,
                summary=f"当前样本不足，无法完成三工具诊断：{error}",
                actualTools=["energy_trend", "locate_anomalies"],
                toolArguments=[{**arguments, "tool": "energy_trend"}, {**arguments, "tool": "locate_anomalies"}],
                dataCoverage=coverage,
                unableToAnswerReason=str(error),
            )
        except ValueError as error:
            return DiagnosisResponse(
                status="BUILDING_NOT_FOUND", reportId=report_id,
                summary=f"当前样本无法回答：{error}",
                dataCoverage=coverage,
                unableToAnswerReason=str(error),
            )
        return DiagnosisResponse(
            status="ANSWERED", reportId=report_id,
            summary=(
                f"{request.building_id} total {trend['evidence']['total_energy_kwh']} kWh across "
                f"{trend['evidence']['sample_count']} samples; {len(anomalies['anomalies'])} readings exceed "
                f"the {anomalies['evidence']['threshold_kwh']} kWh threshold; temperature-energy correlation is "
                f"{weather['pearson_correlation']}."
            ),
            actualTools=["energy_trend", "locate_anomalies", "weather_energy_correlation"],
            toolArguments=[
                {**arguments, "tool": "energy_trend", "aggregation": "daily_sum"},
                {**arguments, "tool": "locate_anomalies", "threshold": "mean_plus_1.5_population_std"},
                {**arguments, "tool": "weather_energy_correlation", "method": "pearson_temperature_energy"},
            ],
            trend=trend,
            anomalies=anomalies,
            weatherCorrelation=weather,
            dataCoverage=coverage,
        )


def _filter_rows(rows: list[dict[str, Any]], request: DiagnosisRequest) -> list[dict[str, Any]]:
    start = as_utc_datetime(request.start_time) if request.start_time else None
    end = as_utc_datetime(request.end_time) if request.end_time else None
    return [
        row for row in rows
        if (start is None or as_utc_datetime(row["timestamp"]) >= start)
        and (end is None or as_utc_datetime(row["timestamp"]) <= end)
    ]


def _data_coverage(rows: list[dict[str, Any]], request: DiagnosisRequest) -> dict[str, Any]:
    """Describe the public subset available to this building/time-range request."""
    matching = [row for row in _filter_rows(rows, request) if row["building_id"] == request.building_id]
    timestamps = [as_iso_z(row["timestamp"]) for row in matching]
    preparation = json.loads((Path(__file__).parents[1] / "data" / "bdg2_panther_education_misty_2016_q1_report.json").read_text(encoding="utf-8"))
    return {
        "source": "bdg2_public_q1_subset",
        "doi": preparation["doi"],
        "license": preparation["license"],
        "preparation": {
            "selectedRowCount": preparation["selected_rows"], "joinedRowCount": preparation["joined_rows"],
            "missingEnergyCount": preparation["missing_energy_count"],
            "missingTemperatureCount": preparation["missing_temperature_count"],
        },
        "requestedTimeRange": {"start": request.start_time or "all", "end": request.end_time or "all"},
        "availableTimeRange": {"start": min(timestamps) if timestamps else None, "end": max(timestamps) if timestamps else None},
        "matchedRowCount": len(matching),
        "missingValueTreatment": "Rows missing required energy or site air temperature are excluded; the preparation report records source missingness.",
    }


def _report_id(request: DiagnosisRequest) -> str:
    raw = "|".join((request.building_id, request.start_time or "", request.end_time or "", request.focus))
    return f"diag-{hashlib.sha256(raw.encode()).hexdigest()[:16]}"
