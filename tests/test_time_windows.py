from fastapi.testclient import TestClient
import pytest

from app.main import create_app


@pytest.mark.parametrize("path", ["/v1/ask", "/v1/diagnosis/report"])
@pytest.mark.parametrize("bounds", [
    {"startTime": "invalid"},
    {"start_time": "2016-01-01T02:00:00Z", "end_time": "2016-01-01T02:00:00+01:00"},
])
def test_bad_time_ranges_are_rejected_before_opening_database(path, bounds):
    client = TestClient(create_app(rows=[]))
    assert client.post(path, json={"question": "能耗趋势", **bounds}).status_code == 422


def test_ask_echoes_actual_bounds_and_rounds_energy_only_after_summing():
    rows = [
        {"building_id": "A", "timestamp": f"2016-02-02T0{i}:00:00Z", "energy_kwh": n, "temperature_c": i}
        for i, n in enumerate([99, 1.0, 0.015, 99])
    ]
    client = TestClient(create_app(rows=rows))
    bounds = {"start_time": "2016-02-02T01:00:00Z", "end_time": "2016-02-02T02:00:00Z"}
    body = {"question": "用电趋势", "building_id": "A", **bounds}
    answer = client.post("/v1/ask", json=body).json()
    assert answer["tool_arguments"] == {"building_id": "A", **bounds}
    call = answer["tool_calls"][0]
    assert call["query_conditions"] == {**answer["tool_arguments"], "aggregation": "daily_sum"}
    assert call["result"]["points"] == [{"date": "2016-02-02", "energy_kwh": 1.02, "sample_count": 2}]
