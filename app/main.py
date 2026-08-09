from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException

from app.agent import ToolFirstAgent
from app.diagnosis import EnergyDiagnosisService
from app.models import AskRequest, AskResponse, DiagnosisRequest, DiagnosisResponse
from app.repository import PostgresEnergyRepository
from app.tools import EnergyAnalysisTools


def create_app(database_url: str | None = None, rows: list[dict[str, object]] | None = None) -> FastAPI:
    app = FastAPI(title="Building Energy AI MVP", version="0.1.0")
    configured_database_url = database_url or os.getenv("DATABASE_URL")

    def load_rows() -> list[dict[str, object]]:
        if rows is not None:
            return rows
        if not configured_database_url:
            raise HTTPException(status_code=503, detail="DATABASE_URL is not configured")
        return PostgresEnergyRepository(configured_database_url).load_rows()

    @app.get("/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "database_configured": bool(configured_database_url or rows is not None)}

    @app.post("/v1/ask", response_model=AskResponse)
    def ask(request: AskRequest) -> AskResponse:
        try:
            tools = EnergyAnalysisTools(load_rows())
            return ToolFirstAgent(tools).ask(request.question, request.building_id)
        except ValueError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error

    @app.post("/v1/diagnosis/report", response_model=DiagnosisResponse)
    def diagnosis_report(request: DiagnosisRequest) -> DiagnosisResponse:
        return EnergyDiagnosisService(load_rows()).report(request)

    return app


app = create_app()

