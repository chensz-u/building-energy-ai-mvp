"""Regression coverage for the public-safe 25-case diagnosis evaluation."""

from app.diagnosis_evaluation import run_diagnosis_evaluation


def test_diagnosis_evaluation_preserves_core_boundaries_and_multi_tool_cases() -> None:
    report = run_diagnosis_evaluation()

    assert report["version"] == "v1"
    assert report["isAccuracyMetric"] is False
    assert report["summary"] == {"caseCount": 25, "failureCount": 0}
    assert all({"caseId", "question", "expectedTools", "actualTools", "passed", "evidence", "failureReason"} <= item.keys() for item in report["results"])

    diagnosis = next(item for item in report["results"] if item["caseId"] == "diagnosis-01")
    assert diagnosis["actualTools"] == ["energy_trend", "locate_anomalies", "weather_energy_correlation"]
    assert diagnosis["evidence"]["trend"]["sample_count"] > 0

    boundary = next(item for item in report["results"] if item["caseId"] == "boundary-bq03")
    assert boundary["actualTools"] == []
    assert boundary["failureReason"] is None
