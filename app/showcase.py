"""Collect the existing three tool results for a compact terminal demonstration."""

from __future__ import annotations

from typing import Any

from app.tools import EnergyAnalysisTools


def build_tool_showcase(tools: EnergyAnalysisTools, building_id: str) -> dict[str, dict[str, Any]]:
    """Execute trend, anomaly, and correlation tools once against the same building sample."""
    return {
        "energy_trend": tools.energy_trend(building_id),
        "locate_anomalies": tools.locate_anomalies(building_id),
        "weather_energy_correlation": tools.weather_energy_correlation(building_id),
    }
