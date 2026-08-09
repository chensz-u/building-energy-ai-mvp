"""Print the fixed energy diagnosis evaluation as JSON or Markdown."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.diagnosis_evaluation import render_diagnosis_markdown, run_diagnosis_evaluation


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    arguments = parser.parse_args()
    report = run_diagnosis_evaluation()
    print(render_diagnosis_markdown(report) if arguments.format == "markdown" else json.dumps(report, ensure_ascii=False, indent=2))
