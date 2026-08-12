import csv
import json
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from app.bdg2 import local_wall_time_to_utc, prepare_subset


def _write_tiny_archive(
    path: Path, *, site: str = "Panther", meter_rows: str | None = None, weather_rows: str | None = None
) -> None:
    root = "upstream/data"
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        archive.writestr(f"{root}/metadata/metadata.csv", "building_id,site_id,electricity,timezone\nPanther_education_Misty,Panther,Yes,US/Eastern\n")
        archive.writestr(
            f"{root}/meters/cleaned/electricity_cleaned.csv",
            meter_rows or "timestamp,Panther_education_Misty\n"
            "2016-01-01 02:00:00,12.5\n"
            "2016-01-01 00:00:00,10\n"
            "2016-01-01 01:00:00,\n"
            "2016-01-01 03:00:00,11\n"
            "2016-04-01 00:00:00,99\n",
        )
        archive.writestr(
            f"{root}/weather/weather.csv",
            weather_rows or "timestamp,site_id,airTemperature\n"
            f"2016-01-01 00:00:00,{site},20\n"
            f"2016-01-01 01:00:00,{site},21\n"
            f"2016-01-01 02:00:00,{site},22\n",
        )


def _manifest(archive: Path, output: Path, report: Path) -> dict[str, object]:
    return {
        "archive_path": str(archive), "archive_size_bytes": archive.stat().st_size,
        "archive_md5": __import__("hashlib").md5(archive.read_bytes()).hexdigest(),
        "building_id": "Panther_education_Misty", "site_id": "Panther",
        "metadata_timezone": "US/Eastern", "source_timezone": "America/New_York",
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
    assert [row["observed_at"] for row in rows] == ["2016-01-01T05:00:00Z", "2016-01-01T07:00:00Z"]
    assert report["raw_meter_rows"] == 5
    assert report["selected_rows"] == 4
    assert report["joined_rows"] == 2
    assert report["missing_energy_count"] == 1
    assert report["missing_temperature_count"] == 1
    assert report["output_time_range_utc"] == {
        "start": "2016-01-01T05:00:00Z", "end": "2016-01-01T07:00:00Z"
    }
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


def test_local_timezone_conversion_has_explicit_dst_policy() -> None:
    assert local_wall_time_to_utc("2016-11-06 01:30:00", "America/New_York") == "2016-11-06T05:30:00Z"
    with pytest.raises(ValueError, match="nonexistent"):
        local_wall_time_to_utc("2016-03-13 02:30:00", "America/New_York")


@pytest.mark.parametrize("kind", ["meter", "weather"])
def test_preparer_rejects_duplicate_selected_timestamp(tmp_path: Path, kind: str) -> None:
    archive = tmp_path / "tiny.zip"
    meter = "timestamp,Panther_education_Misty\n2016-01-01 00:00:00,10\n2016-01-01 00:00:00,11\n"
    weather = "timestamp,site_id,airTemperature\n2016-01-01 00:00:00,Panther,20\n2016-01-01 00:00:00,Panther,21\n"
    _write_tiny_archive(
        archive,
        meter_rows=meter if kind == "meter" else None,
        weather_rows=weather if kind == "weather" else None,
    )

    with pytest.raises(ValueError, match=f"duplicate {kind} timestamp"):
        prepare_subset(_manifest(archive, tmp_path / "out.csv", tmp_path / "report.json"))


def test_preparer_counts_nonfinite_values_as_missing(tmp_path: Path) -> None:
    archive = tmp_path / "tiny.zip"
    _write_tiny_archive(
        archive,
        meter_rows="timestamp,Panther_education_Misty\n2016-01-01 00:00:00,NaN\n2016-01-01 01:00:00,10\n",
        weather_rows="timestamp,site_id,airTemperature\n2016-01-01 00:00:00,Panther,20\n2016-01-01 01:00:00,Panther,Inf\n",
    )

    report = prepare_subset(_manifest(archive, tmp_path / "out.csv", tmp_path / "report.json"))

    assert report["missing_energy_count"] == 1
    assert report["missing_temperature_count"] == 1
    assert report["joined_rows"] == 0
