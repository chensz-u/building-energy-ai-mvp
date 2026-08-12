"""Prepare a small, reproducible BDG2 electricity/weather subset."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import UTC, datetime
from math import isfinite
from pathlib import Path
from typing import Any
from zipfile import ZipFile
from zoneinfo import ZoneInfo


OUTPUT_FIELDS = ("observed_at", "building_id", "energy_kwh", "temperature_c")


def _member(archive: ZipFile, suffix: str) -> str:
    matches = [name for name in archive.namelist() if name.endswith(suffix)]
    if len(matches) != 1:
        raise ValueError(f"archive must contain exactly one {suffix}")
    return matches[0]


def _reader(archive: ZipFile, member: str):
    raw = archive.open(member)
    text_stream = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
    return raw, text_stream, csv.DictReader(text_stream)


def _verify_archive(path: Path, expected_size: int, expected_md5: str) -> None:
    digest = hashlib.md5()
    size = 0
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    if size != expected_size or digest.hexdigest() != expected_md5:
        raise ValueError("archive size or MD5 does not match manifest")


def local_wall_time_to_utc(value: str, timezone_name: str) -> str:
    """Convert site wall time to UTC; choose the earlier fold and reject nonexistent times."""
    local = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    zone = ZoneInfo(timezone_name)
    candidates = []
    for fold in (0, 1):
        candidate = local.replace(tzinfo=zone, fold=fold).astimezone(UTC)
        if candidate.astimezone(zone).replace(tzinfo=None) == local and candidate not in candidates:
            candidates.append(candidate)
    if not candidates:
        raise ValueError(f"nonexistent local timestamp: {value} in {timezone_name}")
    return min(candidates).strftime("%Y-%m-%dT%H:%M:%SZ")


def _finite(value: str) -> float | None:
    try:
        number = float(value)
    except ValueError:
        return None
    return number if isfinite(number) else None


def prepare_subset(manifest: dict[str, Any]) -> dict[str, Any]:
    """Stream the wide meter CSV, join selected rows to site weather, and write evidence."""
    archive_path = Path(manifest["archive_path"])
    _verify_archive(archive_path, int(manifest["archive_size_bytes"]), manifest["archive_md5"])
    building = manifest["building_id"]
    site = manifest["site_id"]
    source_timezone = manifest["source_timezone"]
    start, end = manifest["start_time"], manifest["end_time"]
    raw_meter_rows = selected_rows = missing_energy = missing_temperature = 0
    weather: dict[str, float | None] = {}
    joined: list[tuple[str, float, float]] = []

    with ZipFile(archive_path) as archive:
        raw, text, rows = _reader(archive, _member(archive, "/data/metadata/metadata.csv"))
        metadata_match = any(
            row.get("building_id") == building
            and row.get("site_id") == site
            and row.get("timezone") == manifest["metadata_timezone"]
            for row in rows
        )
        text.close()
        if not metadata_match:
            raise ValueError("selected building/site does not match archive metadata")

        raw, text, rows = _reader(archive, _member(archive, "/data/weather/weather.csv"))
        for row in rows:
            timestamp = row.get("timestamp", "")
            if row.get("site_id") == site and start <= timestamp <= end:
                if timestamp in weather:
                    raise ValueError(f"duplicate weather timestamp: {timestamp}")
                weather[timestamp] = _finite(row.get("airTemperature", "").strip())
        text.close()

        raw, text, rows = _reader(archive, _member(archive, "/data/meters/cleaned/electricity_cleaned.csv"))
        if rows.fieldnames is None or building not in rows.fieldnames:
            text.close()
            raise ValueError("selected building is absent from cleaned electricity data")
        seen_meter_timestamps: set[str] = set()
        for row in rows:
            raw_meter_rows += 1
            timestamp = row["timestamp"]
            if not start <= timestamp <= end:
                continue
            if timestamp in seen_meter_timestamps:
                raise ValueError(f"duplicate meter timestamp: {timestamp}")
            seen_meter_timestamps.add(timestamp)
            selected_rows += 1
            energy = _finite(row.get(building, "").strip())
            temperature = weather.get(timestamp)
            if energy is None:
                missing_energy += 1
            if temperature is None:
                missing_temperature += 1
            if energy is not None and temperature is not None:
                joined.append((timestamp, energy, temperature))
        text.close()

    normalized = sorted(
        ((local_wall_time_to_utc(timestamp, source_timezone), energy, temperature) for timestamp, energy, temperature in joined),
        key=lambda item: item[0],
    )
    normalized_timestamps = [row[0] for row in normalized]
    if len(normalized_timestamps) != len(set(normalized_timestamps)):
        raise ValueError("duplicate normalized UTC timestamp")
    output_path = Path(manifest["output_csv"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=OUTPUT_FIELDS, lineterminator="\n")
        writer.writeheader()
        for timestamp, energy, temperature in normalized:
            writer.writerow({
                "observed_at": timestamp,
                "building_id": building,
                "energy_kwh": format(energy, ".12g"),
                "temperature_c": format(temperature, ".12g"),
            })

    energies = [row[1] for row in joined]
    temperatures = [row[2] for row in joined]
    report = {
        "dataset": manifest["dataset"], "doi": manifest["doi"], "license": manifest["license"],
        "building_id": building, "site_id": site, "start_time": start, "end_time": end,
        "source_timezone": source_timezone,
        "dst_policy": "Ambiguous wall times use the earlier UTC instant (fold=0); nonexistent wall times are rejected if joined.",
        "raw_meter_rows": raw_meter_rows, "selected_rows": selected_rows, "joined_rows": len(joined),
        "output_time_range_utc": {
            "start": normalized_timestamps[0], "end": normalized_timestamps[-1]
        } if normalized_timestamps else None,
        "missing_energy_count": missing_energy, "missing_temperature_count": missing_temperature,
        "energy_kwh_range": [min(energies), max(energies)] if energies else None,
        "temperature_c_range": [min(temperatures), max(temperatures)] if temperatures else None,
        "ground_truth_labels_available": False,
        "error_analysis_limitation": "No ground-truth fault labels are provided, so false-positive/false-negative rates and classification accuracy are not reported.",
    }
    report_path = Path(manifest["output_report"])
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report
