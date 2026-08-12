from pathlib import Path


def test_migration_is_idempotent_and_only_deletes_known_synthetic_buildings() -> None:
    sql = Path("sql/migration.sql").read_text(encoding="utf-8")

    assert "DROP COLUMN IF EXISTS hvac_energy_kwh" in sql
    assert "DROP COLUMN IF EXISTS supply_temp_c" in sql
    assert "DROP COLUMN IF EXISTS return_temp_c" in sql
    assert "NUMERIC(12, 4)" in sql
    assert "building_id IN ('B-01', 'B-02', 'B-03')" in sql
    assert "TRUNCATE" not in sql.upper()


def test_seed_executes_migration_before_inserting_public_rows() -> None:
    source = Path("scripts/seed_data.py").read_text(encoding="utf-8")

    assert source.index("migration_path.read_text") < source.index("INSERT INTO energy_readings")


def test_container_includes_the_runtime_migration() -> None:
    dockerfile = Path("Dockerfile").read_text(encoding="utf-8")

    assert "COPY sql ./sql" in dockerfile
