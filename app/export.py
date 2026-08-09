"""Render small, already-computed energy trend results for terminal or CSV inspection."""

from __future__ import annotations

import csv
from io import StringIO
from typing import Any


def render_trend_csv(trend_result: dict[str, Any]) -> str:
    """Return daily trend points as CSV without writing a runtime data artifact."""
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=["date", "energy_kwh", "sample_count"], lineterminator="\n")
    writer.writeheader()
    for point in trend_result.get("points", []):
        writer.writerow({field: point.get(field) for field in writer.fieldnames})
    return output.getvalue()
