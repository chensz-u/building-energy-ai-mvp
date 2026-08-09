"""Run the fixed evaluation from checked-in artificial CSV data, without PostgreSQL."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.agent import ToolFirstAgent
from app.evaluation_reporting import build_evaluation_report, render_markdown_report
from app.sample_data import load_artificial_sample
from app.tools import EnergyAnalysisTools


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args()
    report = build_evaluation_report(
        ToolFirstAgent(EnergyAnalysisTools(load_artificial_sample())),
        ROOT / "evaluation" / "questions_v1.jsonl",
        ROOT / "evaluation" / "boundary_questions_v1.jsonl",
    )
    print(render_markdown_report(report) if args.format == "markdown" else json.dumps(report, ensure_ascii=False, indent=2))
    if any(not result["passed"] for result in [*report["standard_results"], *report["boundary_results"]]):
        raise SystemExit(1)
