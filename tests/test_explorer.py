from datetime import date
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.sample_data import load_public_sample


def test_diagnosis_keeps_valid_statistics_if_correlation_is_undefined():
    client = TestClient(create_app(rows=load_public_sample()))
    result = client.post("/v1/diagnosis/report", json={
        "startTime": "2016-01-03T23:00Z", "endTime": "2016-01-04T01:00Z",
    }).json()
    assert result["status"] == "INSUFFICIENT_DATA"
    assert result["weatherCorrelation"] is None
    assert result["actualTools"] == ["energy_trend", "locate_anomalies"]
    assert result["trend"]["evidence"]["total_energy_kwh"] == 0
    assert [p["sample_count"] for p in result["trend"]["points"]] == [1, 2]
    assert result["anomalies"]["anomalies"] == []
    assert result["anomalies"]["evidence"]["threshold_kwh"] == 1


def test_empty_period_does_not_misidentify_a_known_building():
    client = TestClient(create_app(rows=[
        {"timestamp": "2016-02-01T00:00Z", "building_id": "A", "temperature_c": 4, "energy_kwh": 1},
        {"timestamp": "2016-03-01T00:00Z", "building_id": "B", "temperature_c": 5, "energy_kwh": 2},
    ]))
    for building, status in (("A", "INSUFFICIENT_DATA"), ("Missing", "BUILDING_NOT_FOUND")):
        window = {"startTime": "2016-03-01"}
        ask = {"question": "用电趋势", "building_id": building, **window}
        assert client.post("/v1/ask", json=ask).json()["status"] == status
        report = client.post("/v1/diagnosis/report", json={"buildingId": building, **window}).json()
        assert report["status"] == status and report["dataCoverage"]["matchedRowCount"] == 0


def test_detail_preserves_gaps_zeroes_and_day_boundaries():
    client = TestClient(create_app(rows=load_public_sample()))
    response = client.get("/v1/readings/day", params={"day": date(2016, 1, 16), "building_id": "Panther_education_Misty"})
    assert response.status_code == 200
    readings = response.json()
    assert [int(r["timestamp"][11:13]) for r in readings] == [*range(8), *range(11, 24)]
    assert any(r["energy_kwh"] == 0 for r in readings)
    assert all(r["timestamp"].startswith("2016-01-16T") for r in readings)
    assert client.get("/v1/readings/day", params={"building_id": "Panther_education_Misty"}).status_code == 422


def test_snapshot_embeds_actual_hourly_readings_and_the_matching_diagnosis():
    from app.dashboard import public_snapshot

    html = public_snapshot()
    published = Path(__file__).resolve().parents[1] / "docs/demo/Building-Energy.html"
    assert published.read_text(encoding="utf-8") == html
    payload = json.loads(html.split('id="snapshot">', 1)[1].split('</script>', 1)[0])
    report = payload["report"]
    assert sum(map(len, payload["days"].values())) == report["dataCoverage"]["matchedRowCount"] == 2180
    assert len(payload["days"]["2016-01-16"]) == 21
    assert len(report["anomalies"]["anomalies"]) == 75
    peak = max(report["anomalies"]["anomalies"], key=lambda row: row["energy_kwh"])
    assert peak["energy_kwh"] == payload["days"]["2016-03-13"][14]["energy_kwh"] == 12.6424
    assert '<script src=' not in html and '<link rel="stylesheet"' not in html
