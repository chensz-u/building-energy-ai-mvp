import csv
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from app.bdg2 import prepare_subset


def _write_tiny_archive(path: Path, *, site: str = "Panther") -> None:
    root = "upstream/data"
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        archive.writestr(f"{root}/metadata/metadata.csv", "building_id,site_id,electricity\nPanther_education_Misty,Panther,Yes\n")
        archive.writestr(
            f"{root}/meters/cleaned/electricity_cleaned.csv",
            "timestamp,Panther_education_Misty\n"
            "2016-01-01 02:00:00,12.5\n"
            "2016-01-01 00:00:00,10\n"
            "2016-01-01 01:00:00,\n"
            "2016-04-01 00:00:00,99\n",
        )
        archive.writestr(
            f"{root}/weather/weather.csv",
            "timestamp,site_id,airTemperature\n"
            f"2016-01-01 00:00:00,{site},20\n"
            f"2016-01-01 01:00:00,{site},21\n"
            f"2016-01-01 02:00:00,{site},\n",
        )


def _manifest(archive: Path, output: Path, report: Path) -> dict[str, object]:
    return {
        "archive_path": str(archive), "archive_size_bytes": archive.stat().st_size,
        "archive_md5": __import__("hashlib").md5(archive.read_bytes()).hexdigest(),
        "building_id": "Panther_education_Misty", "site_id": "Panther",
        "start_time": "2016-01-01 00:00:00", "end_time": "2016-03-31 23:00:00",
        "output_csv": str(output), "output_report": str(report),
        "dataset": "test", "doi": "test", "license": "test",
    }


def test_preparer_streams_join_and_reports_missing_values_deterministically(tmp_path: Path) -> None:
    archive = tmp_path / "tiny.zip"
    output = tmp_path / "subset.csv"
    report_path = tmp_path / "report.json"
    _write_tiny_archive(archive)

    report = prepare_subset(_manifest(archive, output, report_path))

    rows = list(csv.DictReader(output.open(encoding="utf-8", newline="")))
    assert list(rows[0]) == ["observed_at", "building_id", "energy_kwh", "temperature_c"]
    assert [row["observed_at"] for row in rows] == ["2016-01-01T00:00:00Z"]
    assert report["raw_meter_rows"] == 4
    assert report["selected_rows"] == 3
    assert report["joined_rows"] == 1
    assert report["missing_energy_count"] == 1
    assert report["missing_temperature_count"] == 1
    first = (output.read_bytes(), report_path.read_bytes())
    prepare_subset(_manifest(archive, output, report_path))
    assert first == (output.read_bytes(), report_path.read_bytes())


def test_preparer_rejects_metadata_site_mismatch(tmp_path: Path) -> None:
    archive = tmp_path / "tiny.zip"
    _write_tiny_archive(archive)
    manifest = _manifest(archive, tmp_path / "out.csv", tmp_path / "report.json")
    manifest["site_id"] = "Fox"

    with pytest.raises(ValueError, match="metadata"):
        prepare_subset(manifest)
