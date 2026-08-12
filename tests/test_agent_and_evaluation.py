import json
from pathlib import Path

from app.agent import ToolFirstAgent
from app.evaluator import evaluate_boundary_questions, evaluate_questions
from app.evaluation_reporting import build_evaluation_report, render_markdown_report
from app.export import render_trend_csv
from app.showcase import build_tool_showcase
from app.tools import EnergyAnalysisTools


SAMPLE_ROWS = [
    {"timestamp": "2024-07-01T08:00:00", "building_id": "Panther_education_Misty", "energy_kwh": 42.0, "temperature_c": 28.0},
    {"timestamp": "2024-07-01T09:00:00", "building_id": "Panther_education_Misty", "energy_kwh": 44.0, "temperature_c": 29.0},
    {"timestamp": "2024-07-01T10:00:00", "building_id": "Panther_education_Misty", "energy_kwh": 43.0, "temperature_c": 30.0},
    {"timestamp": "2024-07-02T08:00:00", "building_id": "Panther_education_Misty", "energy_kwh": 45.0, "temperature_c": 29.0},
    {"timestamp": "2024-07-02T09:00:00", "building_id": "Panther_education_Misty", "energy_kwh": 46.0, "temperature_c": 30.0},
    {"timestamp": "2024-07-02T10:00:00", "building_id": "Panther_education_Misty", "energy_kwh": 80.0, "temperature_c": 31.0},
]


def test_agent_calls_expected_tool_and_returns_evidence():
    agent = ToolFirstAgent(EnergyAnalysisTools(SAMPLE_ROWS))

    for question, expected_tool in [
        ("查看 B-01 的能耗趋势", "energy_trend"),
        ("定位 B-01 的能耗异常", "locate_anomalies"),
        ("分析天气和能耗关联", "weather_energy_correlation"),
    ]:
        answer = agent.ask(question, building_id="Panther_education_Misty")
        assert answer.tool_calls[0].tool_name == expected_tool
        assert answer.question == question
        assert answer.actual_tool == expected_tool
        assert answer.tool_arguments == {"building_id": "Panther_education_Misty"}
        assert answer.unable_to_answer_reason is None
        assert answer.tool_calls[0].query_conditions["building_id"] == "Panther_education_Misty"
        assert answer.tool_calls[0].evidence_fields == sorted(answer.evidence[0])
        assert answer.evidence
        assert answer.answer


def test_evaluation_set_has_twenty_questions_with_real_tool_expectations():
    dataset = Path("evaluation/questions_v1.jsonl")
    rows = [json.loads(line) for line in dataset.read_text(encoding="utf-8").splitlines() if line]

    assert len(rows) == 20
    assert {row["expected_tool"] for row in rows} == {
        "energy_trend", "locate_anomalies", "weather_energy_correlation"
    }


def test_evaluation_executes_all_questions_with_tool_calls_and_evidence():
    results = evaluate_questions(
        ToolFirstAgent(EnergyAnalysisTools(SAMPLE_ROWS)),
        Path("evaluation/questions_v1.jsonl"),
    )

    assert len(results) == 20
    assert all(result["passed"] for result in results)
    assert all(result["actual_tool"] == result["expected_tool"] for result in results)
    assert all(result["evidence_fields"] for result in results)
    assert all(result["evidence"] for result in results)
    assert all(result["failure_reason"] is None for result in results)
    assert all(result["question"] for result in results)


def test_agent_returns_honest_boundary_statuses_without_fabricated_evidence():
    agent = ToolFirstAgent(EnergyAnalysisTools(SAMPLE_ROWS))

    unsupported = agent.ask("帮我推荐一部电影", building_id="Panther_education_Misty")
    missing_building = agent.ask("查看 B-99 的能耗趋势", building_id="B-99")
    insufficient = ToolFirstAgent(EnergyAnalysisTools([SAMPLE_ROWS[0]])).ask("分析天气和能耗关联", building_id="Panther_education_Misty")

    assert unsupported.status == "UNSUPPORTED_QUESTION"
    assert missing_building.status == "BUILDING_NOT_FOUND"
    assert insufficient.status == "INSUFFICIENT_DATA"
    assert unsupported.tool_calls == missing_building.tool_calls == insufficient.tool_calls == []
    assert unsupported.evidence == missing_building.evidence == insufficient.evidence == []
    assert unsupported.route_decision == "unsupported_question"
    assert unsupported.actual_tool is None
    assert all(answer.unable_to_answer_reason for answer in (unsupported, missing_building, insufficient))


def test_boundary_evaluation_records_expected_honest_statuses():
    boundary_rows = SAMPLE_ROWS
    agent = ToolFirstAgent(EnergyAnalysisTools(boundary_rows))
    results = evaluate_boundary_questions(agent, Path("evaluation/boundary_questions_v1.jsonl"))

    assert {result["expected_status"] for result in results} == {"UNSUPPORTED_QUESTION", "BUILDING_NOT_FOUND"}
    assert all(result["passed"] for result in results)
    assert all(result["evidence_fields"] == [] for result in results)
    assert all(result["evidence"] == [] for result in results)
    assert all(result["failure_reason"] is None for result in results)


def test_trend_export_renders_tool_result_as_small_csv_without_database_artifact():
    result = EnergyAnalysisTools(SAMPLE_ROWS).energy_trend("Panther_education_Misty")

    csv_text = render_trend_csv(result)

    assert csv_text.splitlines()[0] == "date,energy_kwh,sample_count"
    assert "2024-07-01,129.0,3" in csv_text


def test_evaluation_reporting_and_showcase_render_fixed_tool_evidence_without_claiming_accuracy():
    agent = ToolFirstAgent(EnergyAnalysisTools(SAMPLE_ROWS))
    report = build_evaluation_report(
        agent,
        Path("evaluation/questions_v1.jsonl"),
        Path("evaluation/boundary_questions_v1.jsonl"),
    )

    assert report["version"] == "v3"
    assert report["is_accuracy_metric"] is False
    assert report["data_evidence"] == {
        "source": "Building Data Genome Project 2 v1.0",
        "doi": "10.5281/zenodo.3887306",
        "license": "CC-BY-4.0",
        "selected_rows": 2184,
        "joined_rows": 2180,
        "missing_energy_count": 0,
        "missing_temperature_count": 4,
        "ground_truth_labels_available": False,
        "error_analysis_limitation": "No ground-truth fault labels are provided, so false-positive/false-negative rates and classification accuracy are not reported.",
    }
    assert report["anomaly_rule"] == "mean_plus_1.5_population_std"
    assert report["summary"] == {
        "standard_question_count": 20,
        "standard_failure_count": 0,
        "boundary_question_count": 3,
        "boundary_failure_count": 0,
    }
    assert "# Building Energy Fixed Evaluation" in render_markdown_report(report)

    showcase = build_tool_showcase(EnergyAnalysisTools(SAMPLE_ROWS), "Panther_education_Misty")
    assert set(showcase) == {"energy_trend", "locate_anomalies", "weather_energy_correlation"}
    assert all(item["evidence"] for item in showcase.values())
