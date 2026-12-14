import argparse
import json
import os
import sys
from pathlib import Path

root = Path(__file__).parents[1]
sys.path.insert(0, str(root))

from app.agent import ToolFirstAgent
from app.evaluation_reporting import build_evaluation_report, render_markdown_report
from app.repository import database_tools


parser = argparse.ArgumentParser()
parser.add_argument("--format", choices=("json", "markdown"), default="json")
args = parser.parse_args()
with database_tools(os.environ["DATABASE_URL"]) as tools:
    report = build_evaluation_report(
        ToolFirstAgent(tools), root / "evaluation" / "questions_v1.jsonl", root / "evaluation" / "boundary_questions_v1.jsonl"
    )
print(render_markdown_report(report) if args.format == "markdown" else json.dumps(report, ensure_ascii=False, indent=2))
if any(not result["passed"] for result in [*report["standard_results"], *report["boundary_results"]]):
    raise SystemExit(1)
