"""Render the same explorer for a live FastAPI server and a portable public-data report."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path

from app.diagnosis import EnergyDiagnosisService
from app.models import DiagnosisRequest
from app.sample_data import load_public_sample
from app.tools import reading


ASSETS = Path(__file__).parent / "dashboard"


def dashboard(source: str, snapshot: dict | None = None) -> str:
    def asset(filename: str) -> str:
        return (ASSETS / filename).read_text(encoding="utf-8")

    data = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return (
        asset("index.html")
        .replace("{{source}}", source)
        .replace("{{css}}", asset("style.css"))
        .replace("{{js}}", asset("explorer.js"))
        .replace("{{data}}", data)
    )


def public_snapshot() -> str:
    """Never read DATABASE_URL when exporting a portable sample."""
    rows = load_public_sample()
    request = DiagnosisRequest()
    report = EnergyDiagnosisService(rows).report(request)
    days = defaultdict(list)
    for row in rows:
        if row["building_id"] == request.building_id:
            record = reading(row)
            days[record["timestamp"][:10]].append(record)
    return dashboard("BDG2 公开样本", {"report": report.model_dump(by_alias=True), "days": days})
