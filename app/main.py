from __future__ import annotations

from contextlib import asynccontextmanager, contextmanager
import os
from typing import Iterator

from fastapi import FastAPI, HTTPException
from psycopg_pool import ConnectionPool, PoolTimeout

from app.agent import ToolFirstAgent
from app.diagnosis import EnergyDiagnosisService
from app.models import AskRequest, AskResponse, DiagnosisRequest, DiagnosisResponse
from app.repository import read_snapshot
from app.tools import AnalysisTools, EnergyAnalysisTools


def create_app(database_url: str | None = None, rows: list[dict[str, object]] | None = None) -> FastAPI:
    url = database_url or os.getenv("DATABASE_URL")
    offline = EnergyAnalysisTools(rows) if rows is not None else None
    pool = None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        nonlocal pool
        if url and offline is None:
            with ConnectionPool(url, min_size=1, max_size=8, timeout=5, open=False) as pool:
                yield
        else:
            yield

    app = FastAPI(title="Building Energy AI MVP", version="0.2.0", lifespan=lifespan)

    @contextmanager
    def tools() -> Iterator[AnalysisTools]:
        if offline is not None:
            yield offline
        elif pool is None:
            raise HTTPException(status_code=503, detail="DATABASE_URL is not configured")
        else:
            try:
                with pool.connection() as conn, read_snapshot(conn) as repository:
                    yield repository
            except PoolTimeout as error:
                raise HTTPException(status_code=503, detail="Database connection unavailable") from error

    @app.get("/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "database_configured": bool(url or offline is not None)}

    @app.post("/v1/ask", response_model=AskResponse)
    def ask(request: AskRequest) -> AskResponse:
        with tools() as source:
            return ToolFirstAgent(source).ask(
                request.question, request.building_id, start_time=request.start_time, end_time=request.end_time
            )

    @app.post("/v1/diagnosis/report", response_model=DiagnosisResponse)
    def diagnosis_report(request: DiagnosisRequest) -> DiagnosisResponse:
        with tools() as source:
            return EnergyDiagnosisService(source).report(request)

    return app


app = create_app()
