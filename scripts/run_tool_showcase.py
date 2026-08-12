"""Print all three existing energy analysis tool results from PostgreSQL sample rows."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.repository import PostgresEnergyRepository
from app.showcase import build_tool_showcase
from app.tools import EnergyAnalysisTools


if __name__ == "__main__":
    tools = EnergyAnalysisTools(PostgresEnergyRepository(os.environ["DATABASE_URL"]).load_rows())
    print(json.dumps(build_tool_showcase(tools, "Panther_education_Misty"), ensure_ascii=False, indent=2, default=str))
