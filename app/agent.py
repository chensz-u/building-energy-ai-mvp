from __future__ import annotations

from app.models import AskResponse, ToolCall
from app.tools import AnalysisTools, InsufficientDataError, NoReadingsError


class ToolFirstAgent:
    """Routes a question to one analysis tool before producing a cited answer."""

    def __init__(self, tools: AnalysisTools):
        self.tools = tools

    def ask(
        self, question: str, building_id: str, *, start_time: str | None = None, end_time: str | None = None
    ) -> AskResponse:
        if not self._is_energy_question(question):
            return AskResponse(
                status="UNSUPPORTED_QUESTION",
                question=question,
                route_decision="unsupported_question",
                actual_tool=None,
                tool_arguments={},
                unable_to_answer_reason="question_is_outside_energy_analysis_scope",
                answer="当前 MVP 仅能回答建筑能耗趋势、异常定位和天气-能耗关联问题，无法据此回答该问题。",
                tool_calls=[],
                evidence=[],
            )
        tool_name, route_decision = self._choose_tool(question)
        bounds = {key: value for key, value in (("start_time", start_time), ("end_time", end_time)) if value}
        tool_arguments = {"building_id": building_id, **bounds}
        try:
            tools = self.tools.between(start_time, end_time)
            result = getattr(tools, tool_name)(building_id)
        except InsufficientDataError as error:
            return AskResponse(
                status="INSUFFICIENT_DATA", question=question, route_decision=route_decision,
                actual_tool=None, tool_arguments=tool_arguments, unable_to_answer_reason=str(error),
                answer=str(error), tool_calls=[], evidence=[],
            )
        except NoReadingsError as error:
            if bounds and self.tools.has_building(building_id):
                reason = "请求时间范围内没有可用读数。"
                return AskResponse(
                    status="INSUFFICIENT_DATA", question=question, route_decision=route_decision,
                    actual_tool=None, tool_arguments=tool_arguments, unable_to_answer_reason=reason,
                    answer=reason, tool_calls=[], evidence=[],
                )
            return AskResponse(
                status="BUILDING_NOT_FOUND", question=question, route_decision=route_decision,
                actual_tool=None, tool_arguments=tool_arguments, unable_to_answer_reason=str(error),
                answer=f"无法根据当前样本回答：{error}", tool_calls=[], evidence=[],
            )
        evidence = [result["evidence"]]
        return AskResponse(
            status="ANSWERED",
            question=question,
            route_decision=route_decision,
            actual_tool=tool_name,
            tool_arguments=tool_arguments,
            answer=self._answer_for(tool_name, building_id, result),
            tool_calls=[ToolCall(
                tool_name=tool_name,
                arguments=tool_arguments,
                query_conditions={**self._query_conditions(tool_name, building_id), **bounds},
                evidence_fields=sorted(result["evidence"]),
                result=result,
            )],
            evidence=evidence,
        )

    @staticmethod
    def _is_energy_question(question: str) -> bool:
        return any(token in question.lower() for token in ("能耗", "用能", "用电", "能源", "天气", "气温", "温度", "异常", "突增", "告警", "趋势", "能效", "建筑"))

    @staticmethod
    def _choose_tool(question: str) -> tuple[str, str]:
        if any(token in question for token in ("异常", "突增", "定位", "告警")):
            return "locate_anomalies", "anomaly_keywords"
        if any(token in question.lower() for token in ("天气", "温度", "关联", "相关", "关系")):
            return "weather_energy_correlation", "weather_correlation_keywords"
        return "energy_trend", "trend_default"

    @staticmethod
    def _answer_for(tool_name: str, building_id: str, result: dict) -> str:
        if tool_name == "locate_anomalies":
            return f"{building_id} 检出 {len(result['anomalies'])} 条超过统计阈值的读数；请结合工具证据复核。"
        if tool_name == "weather_energy_correlation":
            return f"{building_id} 的温度与能耗 Pearson 相关系数为 {result['pearson_correlation']}；样本范围见工具证据。"
        return f"{building_id} 已按日聚合 {len(result['points'])} 个能耗点；总量和样本数见工具证据。"

    @staticmethod
    def _query_conditions(tool_name: str, building_id: str) -> dict[str, str]:
        """Expose the exact small-sample calculation selected for the answer."""
        conditions = {"building_id": building_id}
        if tool_name == "energy_trend":
            return {**conditions, "aggregation": "daily_sum"}
        if tool_name == "locate_anomalies":
            return {**conditions, "threshold": "mean_plus_1.5_population_std"}
        return {**conditions, "method": "pearson_temperature_energy"}
