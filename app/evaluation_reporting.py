"""Build repeatable JSON and Markdown views of the fixed energy-tool evaluation."""

from __future__ import annotations

import json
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
    preparation = json.loads((Path(__file__).parents[1] / "data" / "bdg2_panther_education_misty_2016_q1_report.json").read_text(encoding="utf-8"))
    return {
        "version": "v3",
        "is_accuracy_metric": False,
        "data_evidence": {
            "source": preparation["dataset"], "doi": preparation["doi"], "license": preparation["license"],
            "selected_rows": preparation["selected_rows"], "joined_rows": preparation["joined_rows"],
            "missing_energy_count": preparation["missing_energy_count"],
            "missing_temperature_count": preparation["missing_temperature_count"],
            "ground_truth_labels_available": preparation["ground_truth_labels_available"],
            "error_analysis_limitation": preparation["error_analysis_limitation"],
        },
        "anomaly_rule": "mean_plus_1.5_population_std",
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
    evidence = report["data_evidence"]
    return "\n".join([
        "# Building Energy Fixed Evaluation",
        "",
        f"- Standard questions: {summary['standard_question_count']}",
        f"- Standard failures: {summary['standard_failure_count']}",
        f"- Boundary questions: {summary['boundary_question_count']}",
        f"- Boundary failures: {summary['boundary_failure_count']}",
        f"- Data: {evidence['source']} ([DOI {evidence['doi']}](https://doi.org/{evidence['doi']}), {evidence['license']})",
        f"- Join coverage: {evidence['joined_rows']}/{evidence['selected_rows']} selected hourly rows",
        f"- Missing source values: energy={evidence['missing_energy_count']}, temperature={evidence['missing_temperature_count']}",
        "- Anomaly threshold: mean + 1.5 x population standard deviation.",
        f"- Error-analysis limit: {evidence['error_analysis_limitation']}",
        "- This validates fixed tool-routing constraints and evidence presence, not model accuracy or energy outcomes.",
    ]) + "\n"
