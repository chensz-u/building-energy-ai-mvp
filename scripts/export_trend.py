"""Print one building's existing trend-tool result as CSV for the interview demo."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.export import render_trend_csv
from app.repository import PostgresEnergyRepository
from app.tools import EnergyAnalysisTools


def main() -> None:
    parser = argparse.ArgumentParser(description="Export the small-sample daily energy trend as CSV.")
    parser.add_argument("--building-id", default="Panther_education_Misty")
    args = parser.parse_args()
    rows = PostgresEnergyRepository(os.environ["DATABASE_URL"]).load_rows()
    print(render_trend_csv(EnergyAnalysisTools(rows).energy_trend(args.building_id)), end="")


if __name__ == "__main__":
    main()
