"""Produce a bounded, multi-tool diagnosis from normalized energy observations."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from app.models import DiagnosisRequest, DiagnosisResponse
from app.tools import AnalysisTools, EnergyAnalysisTools, InsufficientDataError, NoReadingsError
from app.tools import coverage as sample_coverage


class EnergyDiagnosisService:
    """Call all three deterministic tools before writing a data-backed summary."""

    def __init__(self, rows: list[dict[str, Any]] | AnalysisTools) -> None:
        self.tools = EnergyAnalysisTools(rows) if isinstance(rows, list) else rows

    def report(self, request: DiagnosisRequest) -> DiagnosisResponse:
        report_id = _report_id(request)
        tools = self.tools.between(request.start_time, request.end_time)
        if any(token in request.focus.lower() for token in ("预测", "成本", "电影", "股票")):
            return DiagnosisResponse(
                status="UNSUPPORTED_QUESTION", reportId=report_id,
                summary="当前 MVP 只对已有小样本做历史趋势、异常和天气关联分析，不能预测未来能耗或成本。",
                dataCoverage=_data_coverage(tools.coverage(request.building_id), request),
                unableToAnswerReason="focus_is_outside_available_historical_energy_tools",
            )
        try:
            trend = tools.energy_trend(request.building_id)
        except NoReadingsError as error:
            coverage = _data_coverage(sample_coverage(0, None, None), request)
            if not self.tools.has_building(request.building_id):
                return DiagnosisResponse(
                    status="BUILDING_NOT_FOUND", reportId=report_id,
                    summary=f"当前样本无法回答：{error}", dataCoverage=coverage,
                    unableToAnswerReason=str(error),
                )
            return DiagnosisResponse(
                status="INSUFFICIENT_DATA", reportId=report_id,
                summary="请求时间范围内没有可用于诊断的读数。", dataCoverage=coverage,
                unableToAnswerReason="no_rows_in_requested_time_range",
            )
        coverage = _data_coverage(trend["evidence"], request)
        arguments = {"building_id": request.building_id, "start_time": request.start_time, "end_time": request.end_time}
        anomalies = tools.locate_anomalies(request.building_id)
        completed = [
            {**arguments, "tool": "energy_trend", "aggregation": "daily_sum"},
            {**arguments, "tool": "locate_anomalies", "threshold": "mean_plus_1.5_population_std"},
        ]
        try:
            weather = tools.weather_energy_correlation(request.building_id)
        except InsufficientDataError as error:
            return DiagnosisResponse(
                status="INSUFFICIENT_DATA", reportId=report_id,
                summary=f"已计算用电趋势和超限读数。{error}",
                actualTools=["energy_trend", "locate_anomalies"],
                toolArguments=completed, trend=trend, anomalies=anomalies,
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
                *completed,
                {**arguments, "tool": "weather_energy_correlation", "method": "pearson_temperature_energy"},
            ],
            trend=trend,
            anomalies=anomalies,
            weatherCorrelation=weather,
            dataCoverage=coverage,
        )


def _data_coverage(scope: dict[str, Any], request: DiagnosisRequest) -> dict[str, Any]:
    observation = {
        "requestedTimeRange": {"start": request.start_time or "all", "end": request.end_time or "all"},
        "availableTimeRange": scope["data_time_range"],
        "matchedRowCount": scope["sample_count"],
    }
    if request.building_id != "Panther_education_Misty":
        return {"source": "energy_readings", **observation}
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
        **observation,
        "missingValueTreatment": "Rows missing required energy or site air temperature are excluded; the preparation report records source missingness.",
    }


def _report_id(request: DiagnosisRequest) -> str:
    raw = "|".join((request.building_id, request.start_time or "", request.end_time or "", request.focus))
    return f"diag-{hashlib.sha256(raw.encode()).hexdigest()[:16]}"
