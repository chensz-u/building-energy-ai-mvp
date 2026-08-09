"""Contract tests for the deterministic, tool-first energy diagnosis report."""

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


def test_diagnosis_report_is_honest_when_correlation_data_is_insufficient() -> None:
    client = TestClient(create_app(rows=load_artificial_sample()))

    response = client.post("/v1/diagnosis/report", json={"buildingId": "B-03", "focus": "综合诊断"})

    assert response.status_code == 200
    assert response.json()["status"] == "INSUFFICIENT_DATA"
    assert response.json()["unableToAnswerReason"]
