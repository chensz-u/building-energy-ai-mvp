"""Contract tests for the deterministic, tool-first energy diagnosis report."""

from datetime import datetime

from fastapi.testclient import TestClient

from app.main import create_app
from app.sample_data import load_public_sample


def test_diagnosis_report_chains_three_real_tools_and_uses_their_evidence() -> None:
    client = TestClient(create_app(rows=load_public_sample()))

    response = client.post("/v1/diagnosis/report", json={
        "buildingId": "Panther_education_Misty",
        "startTime": "2016-01-01T05:00:00Z",
        "endTime": "2016-04-01T03:00:00Z",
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
        "source": "bdg2_public_q1_subset",
        "doi": "10.5281/zenodo.3887306",
        "license": "CC-BY-4.0",
        "preparation": {"selectedRowCount": 2184, "joinedRowCount": 2180, "missingEnergyCount": 0, "missingTemperatureCount": 4},
        "requestedTimeRange": {"start": "2016-01-01T05:00:00Z", "end": "2016-04-01T03:00:00Z"},
        "availableTimeRange": {"start": "2016-01-01T05:00:00Z", "end": "2016-04-01T03:00:00Z"},
        "matchedRowCount": 2180,
        "missingValueTreatment": "Rows missing required energy or site air temperature are excluded; the preparation report records source missingness.",
    }
    assert body["trend"]["evidence"]["data_time_range"] == {"start": "2016-01-01T05:00:00Z", "end": "2016-04-01T03:00:00Z"}


def test_diagnosis_report_is_honest_when_correlation_data_is_insufficient() -> None:
    rows = [*load_public_sample(), {"timestamp": "2016-01-01T00:00:00Z", "building_id": "Test_single_row", "energy_kwh": 1.0, "temperature_c": 20.0}]
    client = TestClient(create_app(rows=rows))

    response = client.post("/v1/diagnosis/report", json={"buildingId": "Test_single_row", "focus": "综合诊断"})

    assert response.status_code == 200
    assert response.json()["status"] == "INSUFFICIENT_DATA"
    assert response.json()["unableToAnswerReason"]
    assert response.json()["dataCoverage"]["matchedRowCount"] == 1


def test_diagnosis_keeps_iso_time_range_rows_when_repository_returns_datetimes() -> None:
    rows = [{**row, "timestamp": datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00"))} for row in load_public_sample()]
    client = TestClient(create_app(rows=rows))

    response = client.post("/v1/diagnosis/report", json={
        "buildingId": "Panther_education_Misty",
        "startTime": "2016-01-01T05:00:00Z",
        "endTime": "2016-04-01T03:00:00Z",
        "focus": "综合诊断",
    })

    assert response.status_code == 200
    assert response.json()["dataCoverage"]["matchedRowCount"] == 2180
    assert response.json()["dataCoverage"]["availableTimeRange"]["start"] == "2016-01-01T05:00:00Z"
