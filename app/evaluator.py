from __future__ import annotations

import json
from pathlib import Path

from app.agent import ToolFirstAgent


def evaluate_questions(agent: ToolFirstAgent, dataset_path: Path) -> list[dict[str, object]]:
    """Run the fixed question set and record tool/evidence checks without scoring model quality."""
    results: list[dict[str, object]] = []
    for line in dataset_path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        case = json.loads(line)
        failure_reason: str | None = None
        actual_tool: str | None = None
        evidence_fields: list[str] = []
        evidence: list[dict[str, object]] = []
        try:
            response = agent.ask(case["question"], building_id=case.get("building_id", "B-01"))
            actual_tool = response.tool_calls[0].tool_name if response.tool_calls else None
            evidence = response.evidence
            evidence_fields = sorted({key for evidence in response.evidence for key in evidence})
            if response.status != "ANSWERED" or actual_tool != case["expected_tool"]:
                failure_reason = "unexpected_tool"
            elif not evidence_fields:
                failure_reason = "missing_evidence"
        except Exception as error:  # Evaluation records execution failure instead of hiding it.
            failure_reason = f"execution_error:{type(error).__name__}"
        results.append({
            "id": case["id"],
            "question": case["question"],
            "expected_tool": case["expected_tool"],
            "actual_tool": actual_tool,
            "passed": failure_reason is None,
            "evidence": evidence,
            "evidence_fields": evidence_fields,
            "failure_reason": failure_reason,
        })
    return results


def evaluate_boundary_questions(agent: ToolFirstAgent, dataset_path: Path) -> list[dict[str, object]]:
    """Record whether unsupported or underspecified questions remain explicit."""
    results: list[dict[str, object]] = []
    for line in dataset_path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        case = json.loads(line)
        response = agent.ask(case["question"], building_id=case.get("building_id", "B-01"))
        results.append({
            "id": case["id"],
            "question": case["question"],
            "expected_status": case["expected_status"],
            "actual_status": response.status,
            "passed": response.status == case["expected_status"],
            "evidence": response.evidence,
            "evidence_fields": sorted({key for evidence in response.evidence for key in evidence}),
            "failure_reason": None if response.status == case["expected_status"] else "unexpected_status",
        })
    return results

