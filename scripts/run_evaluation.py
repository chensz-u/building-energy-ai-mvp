import json
import os
import sys
from pathlib import Path

root = Path(__file__).parents[1]
sys.path.insert(0, str(root))

from app.agent import ToolFirstAgent
from app.evaluator import evaluate_boundary_questions, evaluate_questions
from app.repository import PostgresEnergyRepository
from app.tools import EnergyAnalysisTools


rows = PostgresEnergyRepository(os.environ["DATABASE_URL"]).load_rows()
agent = ToolFirstAgent(EnergyAnalysisTools(rows))
standard_results = evaluate_questions(agent, root / "evaluation" / "questions_v1.jsonl")
boundary_results = evaluate_boundary_questions(agent, root / "evaluation" / "boundary_questions_v1.jsonl")
report = {
    "version": "v2",
    "summary": {
        "standard_question_count": len(standard_results),
        "standard_failure_count": sum(not result["passed"] for result in standard_results),
        "boundary_question_count": len(boundary_results),
        "boundary_failure_count": sum(not result["passed"] for result in boundary_results),
    },
    "standard_results": standard_results,
    "boundary_results": boundary_results,
}
print(json.dumps(report, ensure_ascii=False, indent=2))
if any(not result["passed"] for result in [*standard_results, *boundary_results]):
    raise SystemExit(1)
