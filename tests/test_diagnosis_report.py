"""Contract tests for the deterministic, tool-first energy diagnosis report."""

from datetime import datetime

from fastapi.testclient import TestClient

from app.main import create_app
from app.sample_data import load_artificial_sample


def test_diagnosis_report_chains_three_real_tools_and_uses_their_evidence() -> None:
    client = TestClient(create_app(rows=load_artificial_sample()))

    response = client.post("/v1/diagnosis/report", json={
        "buildingId": "B-01",
        "startTime": "2024-07-01T00:00:00Z",
        "endTime": "2024-07-03T23:59:59Z",
        "focus": "综合诊断",
    })

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ANSWERED"
    assert body["actualTools"] == ["energy_trend", "locate_anomalies", "weather_energy_correlation"]
    assert body["reportId"].startswith("diag-")
    assert body["trend"]["evidence"]["sample_count"] > 0
    assert body["anomalies"]["evidence"]["threshold_kwh"] > 0
    assert "pearson_correlation" in body["weatherCorrelation"]
    assert "total" in body["summary"]
    assert body["dataCoverage"] == {
        "source": "artificial_sanitized_sample",
        "requestedTimeRange": {"start": "2024-07-01T00:00:00Z", "end": "2024-07-03T23:59:59Z"},
        "availableTimeRange": {"start": "2024-07-01T08:00:00Z", "end": "2024-07-03T10:00:00Z"},
        "matchedRowCount": 9,
        "missingValueTreatment": "Rows missing required analysis fields are excluded; this artificial sample has no excluded rows.",
    }
    assert body["trend"]["evidence"]["data_time_range"] == {"start": "2024-07-01T08:00:00Z", "end": "2024-07-03T10:00:00Z"}


def test_diagnosis_report_is_honest_when_correlation_data_is_insufficient() -> None:
    client = TestClient(create_app(rows=load_artificial_sample()))

    response = client.post("/v1/diagnosis/report", json={"buildingId": "B-03", "focus": "综合诊断"})

    assert response.status_code == 200
    assert response.json()["status"] == "INSUFFICIENT_DATA"
    assert response.json()["unableToAnswerReason"]
    assert response.json()["dataCoverage"]["matchedRowCount"] == 1


def test_diagnosis_keeps_iso_time_range_rows_when_repository_returns_datetimes() -> None:
    rows = [{**row, "timestamp": datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00"))} for row in load_artificial_sample()]
    client = TestClient(create_app(rows=rows))

    response = client.post("/v1/diagnosis/report", json={
        "buildingId": "B-01",
        "startTime": "2024-07-01T00:00:00Z",
        "endTime": "2024-07-03T23:59:59Z",
        "focus": "综合诊断",
    })

    assert response.status_code == 200
    assert response.json()["dataCoverage"]["matchedRowCount"] == 9
    assert response.json()["dataCoverage"]["availableTimeRange"]["start"] == "2024-07-01T08:00:00Z"
