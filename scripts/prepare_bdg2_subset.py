"""Prepare the pinned public BDG2 subset."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.bdg2 import prepare_subset
from app.data_provenance import load_manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    arguments = parser.parse_args()
    manifest_path = arguments.manifest.resolve()
    manifest = load_manifest(manifest_path)
    for key in ("archive_path", "output_csv", "output_report"):
        manifest[key] = str((ROOT / manifest[key]).resolve())
    print(json.dumps(prepare_subset(manifest), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
