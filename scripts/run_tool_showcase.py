"""Print all three existing energy analysis tool results from PostgreSQL sample rows."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.repository import database_tools
from app.showcase import build_tool_showcase


if __name__ == "__main__":
    with database_tools(os.environ["DATABASE_URL"]) as tools:
        print(json.dumps(build_tool_showcase(tools, "Panther_education_Misty"), ensure_ascii=False, indent=2, default=str))
