"""Fixed, terminal-readable demonstration of the bounded tool-first MVP."""

from __future__ import annotations

from app.agent import ToolFirstAgent
from app.sample_data import load_public_sample
from app.tools import EnergyAnalysisTools


def run_interview_demo() -> dict[str, object]:
    """Run two available tools and one honest out-of-scope question on sample data."""
    building_id = "Panther_education_Misty"
    agent = ToolFirstAgent(EnergyAnalysisTools(load_public_sample()))
    requests = (
        ("trend", "查看 Panther_education_Misty 的能耗趋势"),
        ("anomaly", "定位 Panther_education_Misty 的能耗异常"),
        ("boundary", "帮我推荐一部电影"),
    )
    cases = []
    for case, question in requests:
        response = agent.ask(question, building_id)
        cases.append(
            {
                "case": case,
                "status": response.status,
                "actualTool": response.actual_tool,
                "toolArguments": response.tool_arguments,
                "evidence": response.evidence[0] if response.evidence else {},
                "unableToAnswerReason": response.unable_to_answer_reason,
                "answer": response.answer,
            }
        )
    return {
        "version": "v1",
        "dataScope": "public_bdg2_q1_subset",
        "cases": cases,
    }


def render_interview_demo_markdown(report: dict[str, object]) -> str:
    """Render a short demo artifact with tool choices and evidence, not unsupported claims."""
    lines = ["# Energy MVP Interview Demo", "", "Public BDG2 subset; correlation is not causation and fault labels are unavailable.", ""]
    for case in report["cases"]:
        lines.extend(
            [
                f"## {case['case']}",
                f"- status / tool: {case['status']} / {case['actualTool'] or 'none'}",
                f"- tool arguments: {case['toolArguments']}",
                f"- evidence: {case['evidence']}",
                f"- unable reason: {case['unableToAnswerReason'] or 'none'}",
                f"- answer: {case['answer']}",
                "",
            ]
        )
    return "\n".join(lines)
