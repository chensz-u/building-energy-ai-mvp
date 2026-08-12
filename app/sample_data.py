"""Load the checked-in normalized public BDG2 subset."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


PUBLIC_SAMPLE_PATH = Path(__file__).parents[1] / "data" / "bdg2_panther_education_misty_2016_q1.csv"


def load_public_sample() -> list[dict[str, Any]]:
    """Convert the normalized public CSV into rows used by analysis tools."""
    numeric_fields = {"energy_kwh", "temperature_c"}
    with PUBLIC_SAMPLE_PATH.open(encoding="utf-8", newline="") as source:
        return [
            {
                "timestamp": row["observed_at"],
                "building_id": row["building_id"],
                **{field: float(row[field]) for field in numeric_fields},
            }
            for row in csv.DictReader(source)
        ]
