"""Load the checked-in artificial energy sample for offline evaluation and CI."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


SAMPLE_PATH = Path(__file__).parents[1] / "data" / "energy_readings_sample.csv"


def load_artificial_sample() -> list[dict[str, Any]]:
    """Convert the public CSV into the same normalized rows used by analysis tools."""
    numeric_fields = {"energy_kwh", "temperature_c", "hvac_energy_kwh", "supply_temp_c", "return_temp_c"}
    with SAMPLE_PATH.open(encoding="utf-8", newline="") as source:
        return [
            {
                "timestamp": row["observed_at"],
                "building_id": row["building_id"],
                **{field: float(row[field]) for field in numeric_fields},
            }
            for row in csv.DictReader(source)
        ]
