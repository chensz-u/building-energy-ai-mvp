"""Migrate and seed the normalized public BDG2 subset."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))

from app.sample_data import load_public_sample


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()

    import psycopg

    database_url = os.environ["DATABASE_URL"]
    migration_path = ROOT / "sql" / "migration.sql"
    with psycopg.connect(database_url) as connection, connection.cursor() as cursor:
        cursor.execute(migration_path.read_text(encoding="utf-8"))
        for row in load_public_sample():
            cursor.execute(
                """INSERT INTO energy_readings (observed_at, building_id, energy_kwh, temperature_c)
                   VALUES (%(timestamp)s, %(building_id)s, %(energy_kwh)s, %(temperature_c)s)
                   ON CONFLICT (observed_at, building_id) DO UPDATE SET energy_kwh = EXCLUDED.energy_kwh,
                       temperature_c = EXCLUDED.temperature_c""",
                row,
            )
        connection.commit()


if __name__ == "__main__":
    main()
