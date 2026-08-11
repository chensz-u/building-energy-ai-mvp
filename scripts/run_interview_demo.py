"""Print the fixed energy MVP interview replay as JSON or Markdown."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.interview_demo import render_interview_demo_markdown, run_interview_demo


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    arguments = parser.parse_args()
    report = run_interview_demo()
    print(render_interview_demo_markdown(report) if arguments.format == "markdown" else json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
