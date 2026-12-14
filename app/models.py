from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.time_utils import as_utc_datetime


class TimeWindow(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    start_time: str | None = Field(default=None, alias="startTime")
    end_time: str | None = Field(default=None, alias="endTime")

    @model_validator(mode="after")
    def check_bounds(self):
        start = as_utc_datetime(self.start_time) if self.start_time is not None else None
        end = as_utc_datetime(self.end_time) if self.end_time is not None else None
        if start and end and start > end:
            raise ValueError("start_time cannot be after end_time")
        return self


class AskRequest(TimeWindow):
    question: str = Field(min_length=2, max_length=300)
    building_id: str = Field(default="Panther_education_Misty", min_length=1, max_length=40)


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


class DiagnosisRequest(TimeWindow):
    """Input boundary for a public-subset, multi-tool diagnosis report."""

    building_id: str = Field(default="Panther_education_Misty", alias="buildingId", min_length=1, max_length=40)
    focus: str = Field(default="综合诊断", min_length=2, max_length=80)


class DiagnosisResponse(BaseModel):
    """Evidence-first output for the limited normalized public subset."""

    model_config = ConfigDict(populate_by_name=True)

    status: Literal["ANSWERED", "INSUFFICIENT_DATA", "BUILDING_NOT_FOUND", "UNSUPPORTED_QUESTION"]
    report_id: str = Field(alias="reportId")
    summary: str
    actual_tools: list[str] = Field(default_factory=list, alias="actualTools")
    tool_arguments: list[dict[str, Any]] = Field(default_factory=list, alias="toolArguments")
    trend: dict[str, Any] | None = None
    anomalies: dict[str, Any] | None = None
    weather_correlation: dict[str, Any] | None = Field(default=None, alias="weatherCorrelation")
    data_coverage: dict[str, Any] = Field(default_factory=dict, alias="dataCoverage")
    unable_to_answer_reason: str | None = Field(default=None, alias="unableToAnswerReason")
