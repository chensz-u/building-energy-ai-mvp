import os
from pathlib import Path

import psycopg

from app.sample_data import load_public_sample


database_url = os.environ["DATABASE_URL"]
migration_path = Path(__file__).parents[1] / "sql" / "migration.sql"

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

