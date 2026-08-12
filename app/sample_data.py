"""Load the checked-in normalized public BDG2 subset."""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path
from typing import Any


PUBLIC_SAMPLE_PATH = Path(__file__).parents[1] / "data" / "bdg2_panther_education_misty_2016_q1.csv"


def normalize_public_csv_rows(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Normalize exactly once for both analysis and PostgreSQL seeding."""
    return [
        {
            "timestamp": row["observed_at"],
            "building_id": row["building_id"],
            "energy_kwh": Decimal(row["energy_kwh"]).quantize(Decimal("0.0001")),
            "temperature_c": Decimal(row["temperature_c"]).quantize(Decimal("0.0001")),
        }
        for row in rows
    ]


def summarize_normalized_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Return exact parity evidence shared by CSV loading and database seeding."""
    return {"row_count": len(rows), "total_energy_kwh": sum((row["energy_kwh"] for row in rows), Decimal(0))}


def load_public_sample() -> list[dict[str, Any]]:
    """Convert the normalized public CSV into rows used by analysis tools."""
    with PUBLIC_SAMPLE_PATH.open(encoding="utf-8", newline="") as source:
        return normalize_public_csv_rows(list(csv.DictReader(source)))
