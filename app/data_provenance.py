"""Strict provenance contract for the checked-in BDG2 subset."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


EXPECTED = {
    "dataset": "Building Data Genome Project 2 v1.0",
    "doi": "10.5281/zenodo.3887306",
    "license": "CC-BY-4.0",
    "zenodo_record_url": "https://zenodo.org/records/3887306",
    "zenodo_file_key": "buds-lab/building-data-genome-project-2-v1.0.zip",
    "source_url": "https://zenodo.org/records/3887306/files/buds-lab/building-data-genome-project-2-v1.0.zip?download=1",
    "archive_md5": "44393dc4cf61e84dec105e955368c890",
    "archive_size_bytes": 595_266_464,
    "archive_path": "data/cache/building-data-genome-project-2-v1.0.zip",
    "building_id": "Panther_education_Misty",
    "site_id": "Panther",
    "metadata_timezone": "US/Eastern",
    "source_timezone": "America/New_York",
    "start_time": "2016-01-01 00:00:00",
    "end_time": "2016-03-31 23:00:00",
    "output_csv": "data/bdg2_panther_education_misty_2016_q1.csv",
    "output_report": "data/bdg2_panther_education_misty_2016_q1_report.json",
    "attribution": "Miller et al., Building Data Genome Project 2 v1.0; licensed CC BY 4.0.",
}


def load_manifest(path: Path) -> dict[str, Any]:
    """Load a manifest only when every pinned provenance field matches."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid provenance manifest: {exc}") from exc
    expected_source_url = f"{value.get('zenodo_record_url')}/files/{value.get('zenodo_file_key')}?download=1" if isinstance(value, dict) else ""
    if (
        not isinstance(value, dict)
        or any(value.get(key) != expected for key, expected in EXPECTED.items())
        or value.get("source_url") != expected_source_url
    ):
        raise ValueError("provenance manifest does not match the pinned public-data contract")
    return value
