"""Migrate and seed the normalized public BDG2 subset."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.sample_data import load_public_sample


def seed(database_url: str) -> None:
    import psycopg

    migration_path = ROOT / "sql" / "migration.sql"
    with psycopg.connect(database_url) as connection, connection.cursor() as cursor:
        cursor.execute((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
        cursor.execute(migration_path.read_text(encoding="utf-8"))
        cursor.executemany(
            """INSERT INTO energy_readings AS existing (observed_at, building_id, energy_kwh, temperature_c)
               VALUES (%(timestamp)s, %(building_id)s, %(energy_kwh)s, %(temperature_c)s)
               ON CONFLICT (observed_at, building_id) DO UPDATE
               SET energy_kwh = EXCLUDED.energy_kwh, temperature_c = EXCLUDED.temperature_c
               WHERE (existing.energy_kwh, existing.temperature_c)
                  IS DISTINCT FROM (EXCLUDED.energy_kwh, EXCLUDED.temperature_c)""",
            load_public_sample(),
        )


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    seed(os.environ["DATABASE_URL"])


if __name__ == "__main__":
    main()
