from typing import Any, Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=300)
    building_id: str = Field(default="B-01", min_length=1, max_length=40)


class ToolCall(BaseModel):
    tool_name: str
    arguments: dict[str, Any]
    query_conditions: dict[str, Any]
    evidence_fields: list[str]
    result: dict[str, Any]


class AskResponse(BaseModel):
    status: Literal["ANSWERED", "UNSUPPORTED_QUESTION", "BUILDING_NOT_FOUND", "INSUFFICIENT_DATA"]
    question: str
    route_decision: str
    actual_tool: str | None
    tool_arguments: dict[str, Any]
    unable_to_answer_reason: str | None = None
    answer: str
    tool_calls: list[ToolCall]
    evidence: list[dict[str, Any]]

