"""Regression coverage for the fixed energy interview demonstration."""

import subprocess
import sys
from pathlib import Path

from app.interview_demo import run_interview_demo


def test_interview_demo_shows_trend_anomaly_and_honest_boundary_output() -> None:
    report = run_interview_demo()

    assert report["version"] == "v1"
    assert report["dataScope"] == "artificial_sanitized_sample"
    cases = {item["case"]: item for item in report["cases"]}
    assert cases["trend"]["actualTool"] == "energy_trend"
    assert cases["trend"]["evidence"]["data_time_range"]["start"] == "2024-07-01T08:00:00Z"
    assert cases["anomaly"]["actualTool"] == "locate_anomalies"
    assert cases["boundary"]["status"] == "UNSUPPORTED_QUESTION"
    assert cases["boundary"]["unableToAnswerReason"] == "question_is_outside_energy_analysis_scope"


def test_interview_demo_script_runs_from_the_repository_root() -> None:
    root = Path(__file__).parents[1]

    result = subprocess.run(
        [sys.executable, "scripts/run_interview_demo.py", "--format", "markdown"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "# Energy MVP Interview Demo" in result.stdout
