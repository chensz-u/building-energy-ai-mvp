"""Replay core routing, boundary handling, and multi-tool diagnoses over fixed sample data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.agent import ToolFirstAgent
from app.diagnosis import EnergyDiagnosisService
from app.models import DiagnosisRequest
from app.sample_data import load_public_sample
from app.tools import EnergyAnalysisTools


ROOT = Path(__file__).parents[1]
CORE_DATASET = ROOT / "evaluation" / "questions_v1.jsonl"
BOUNDARY_DATASET = ROOT / "evaluation" / "boundary_questions_v1.jsonl"


def run_diagnosis_evaluation() -> dict[str, Any]:
    """Generate a 25-case constraint report; it is not a model-accuracy score."""
    rows = load_public_sample()
    agent = ToolFirstAgent(EnergyAnalysisTools(rows))
    diagnosis = EnergyDiagnosisService(rows)
    results = [*_core_results(agent), *_boundary_results(agent), *_multi_tool_results(diagnosis)]
    return {
        "version": "v1",
        "isAccuracyMetric": False,
        "dataSource": "Building Data Genome Project 2 v1.0 public Q1 subset; DOI 10.5281/zenodo.3887306.",
        "summary": {"caseCount": len(results), "failureCount": sum(not item["passed"] for item in results)},
        "results": results,
    }


def render_diagnosis_markdown(report: dict[str, Any]) -> str:
    """Render a compact diagnosis evaluation artifact for the repository."""
    summary = report["summary"]
    return "\n".join([
        "# Energy Diagnosis Evaluation",
        "",
        f"- Cases: {summary['caseCount']}",
        f"- Failed constraints: {summary['failureCount']}",
        "- Covers 20 core routes, 3 honest boundary responses, and 2 three-tool diagnosis reports.",
        "- Uses the public BDG2 Q1 subset (DOI 10.5281/zenodo.3887306); no fault labels are available.",
        "- This is a deterministic constraint replay, not an accuracy, energy-saving, or production-performance metric.",
    ]) + "\n"


def _core_results(agent: ToolFirstAgent) -> list[dict[str, Any]]:
    results = []
    for case in _read_jsonl(CORE_DATASET):
        response = agent.ask(case["question"], case["building_id"])
        actual_tools = [response.actual_tool] if response.actual_tool else []
        passed = response.status == "ANSWERED" and actual_tools == [case["expected_tool"]] and bool(response.evidence)
        results.append({
            "caseId": f"core-{case['id']}", "question": case["question"], "expectedTools": [case["expected_tool"]],
            "actualTools": actual_tools, "passed": passed, "evidence": response.evidence,
            "failureReason": None if passed else "unexpected_route_or_missing_evidence",
        })
    return results


def _boundary_results(agent: ToolFirstAgent) -> list[dict[str, Any]]:
    results = []
    for case in _read_jsonl(BOUNDARY_DATASET):
        response = agent.ask(case["question"], case["building_id"])
        passed = response.status == case["expected_status"] and response.unable_to_answer_reason is not None
        results.append({
            "caseId": f"boundary-{case['id']}", "question": case["question"], "expectedTools": [],
            "actualTools": [], "passed": passed, "evidence": response.evidence,
            "failureReason": None if passed else "unexpected_boundary_response",
        })
    return results


def _multi_tool_results(diagnosis: EnergyDiagnosisService) -> list[dict[str, Any]]:
    cases = (
        ("diagnosis-01", "对 Panther_education_Misty 做历史综合能耗诊断", "Panther_education_Misty"),
        ("diagnosis-02", "对 Panther_education_Misty 做趋势、异常和天气关联诊断", "Panther_education_Misty"),
    )
    expected_tools = ["energy_trend", "locate_anomalies", "weather_energy_correlation"]
    results = []
    for case_id, question, building_id in cases:
        response = diagnosis.report(DiagnosisRequest(buildingId=building_id, focus="综合诊断"))
        evidence = {
            "trend": response.trend["evidence"] if response.trend else {},
            "anomalies": response.anomalies["evidence"] if response.anomalies else {},
            "weather": response.weather_correlation.get("evidence", {}) if response.weather_correlation else {},
        }
        passed = response.status == "ANSWERED" and response.actual_tools == expected_tools and all(evidence.values())
        results.append({
            "caseId": case_id, "question": question, "expectedTools": expected_tools,
            "actualTools": response.actual_tools, "passed": passed, "evidence": evidence,
            "failureReason": None if passed else response.unable_to_answer_reason or "multi_tool_evidence_missing",
        })
    return results


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
