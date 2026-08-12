import json
from pathlib import Path

import pytest

from app.data_provenance import load_manifest


def test_manifest_pins_public_source_and_selected_subset() -> None:
    manifest = load_manifest(Path("data/bdg2_subset_manifest.json"))

    assert manifest["doi"] == "10.5281/zenodo.3887306"
    assert manifest["license"] == "CC-BY-4.0"
    assert manifest["archive_md5"] == "44393dc4cf61e84dec105e955368c890"
    assert manifest["archive_size_bytes"] == 595_266_464
    assert manifest["building_id"] == "Panther_education_Misty"
    assert manifest["site_id"] == "Panther"
    assert manifest["start_time"] == "2016-01-01 00:00:00"
    assert manifest["end_time"] == "2016-03-31 23:00:00"


def test_manifest_rejects_unknown_source_url(tmp_path: Path) -> None:
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"source_url": "https://example.invalid/data.zip"}), encoding="utf-8")

    with pytest.raises(ValueError, match="manifest"):
        load_manifest(path)
