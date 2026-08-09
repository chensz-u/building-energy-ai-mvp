"""Build repeatable JSON and Markdown views of the fixed energy-tool evaluation."""

from __future__ import annotations

from pathlib import Path

from app.agent import ToolFirstAgent
from app.evaluator import evaluate_boundary_questions, evaluate_questions


def build_evaluation_report(
    agent: ToolFirstAgent,
    standard_dataset: Path,
    boundary_dataset: Path,
) -> dict[str, object]:
    """Run all fixed questions and keep failures explicit without scoring model quality."""
    standard_results = evaluate_questions(agent, standard_dataset)
    boundary_results = evaluate_boundary_questions(agent, boundary_dataset)
    return {
        "version": "v3",
        "is_accuracy_metric": False,
        "summary": {
            "standard_question_count": len(standard_results),
            "standard_failure_count": sum(not result["passed"] for result in standard_results),
            "boundary_question_count": len(boundary_results),
            "boundary_failure_count": sum(not result["passed"] for result in boundary_results),
        },
        "standard_results": standard_results,
        "boundary_results": boundary_results,
    }


def render_markdown_report(report: dict[str, object]) -> str:
    """Render a short report that points readers to the detailed JSON evidence."""
    summary = report["summary"]
    return "\n".join([
        "# Building Energy Fixed Evaluation",
        "",
        f"- Standard questions: {summary['standard_question_count']}",
        f"- Standard failures: {summary['standard_failure_count']}",
        f"- Boundary questions: {summary['boundary_question_count']}",
        f"- Boundary failures: {summary['boundary_failure_count']}",
        "- This validates fixed tool-routing constraints and evidence presence, not model accuracy or energy outcomes.",
    ]) + "\n"
