"""Use an isolated schema. Point ENERGY_TEST_DATABASE_URL at a disposable PostgreSQL database."""
import os
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
import pytest

from app.main import create_app
from app.repository import read_snapshot
from app.sample_data import load_public_sample
from scripts import seed_data


URL = os.getenv("ENERGY_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="ENERGY_TEST_DATABASE_URL not set")
BUILDING = "Panther_education_Misty"
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def database():
    schema = "energy_test_" + uuid4().hex
    name = sql.Identifier(schema)
    with psycopg.connect(URL, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(name))
        try:
            dsn = make_conninfo(URL, options=f"-c search_path={schema} -c timezone=America/New_York")
            with psycopg.connect(dsn) as db:
                db.execute((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
                db.execute("ALTER TABLE energy_readings ADD COLUMN hvac_energy_kwh numeric")
                db.execute("DROP INDEX idx_energy_readings_building_time")
                db.execute("""INSERT INTO energy_readings (observed_at, building_id, energy_kwh, temperature_c)
                              VALUES ('2016-01-01 05:00Z', 'B-01', 0, 0),
                                     ('2016-01-01 05:00Z', 'Other', 900, 2),
                                     ('2016-01-01 06:00Z', 'Other', 900, 4)""")
            seed_data.seed(dsn)
            yield dsn
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(name))


def test_upgrade_rebuilds_missing_index_and_avoids_rewriting_unchanged_samples(database):
    with psycopg.connect(database, autocommit=True) as db:
        query = "SELECT observed_at, xmin::text FROM energy_readings WHERE building_id = %s ORDER BY observed_at"
        versions = db.execute(query, (BUILDING,)).fetchall()
        assert len(versions) == 2180
        assert db.execute("SELECT count(*) FROM energy_readings WHERE building_id = 'B-01'").fetchone() == (0,)
        assert db.execute("SELECT count(*) FROM energy_readings WHERE building_id = 'Other'").fetchone() == (2,)
        assert db.execute("SELECT to_regclass('idx_energy_readings_building_time') IS NOT NULL").fetchone()[0]
        seed_data.seed(database)
        assert db.execute(query, (BUILDING,)).fetchall() == versions


@pytest.fixture(scope="module")
def client(database):
    with TestClient(create_app(database_url=database)) as client:
        yield client


@pytest.mark.parametrize("question", ["用电趋势", "能耗异常", "温度与能耗关联"])
def test_database_matches_offline_for_each_tool(client, question):
    offline = TestClient(create_app(rows=load_public_sample()))
    for bounds in ({}, {"start_time": "2016-01-03T22:00:00Z", "end_time": "2016-01-07T01:00:00Z"}):
        body = {"building_id": BUILDING, "question": question, **bounds}
        actual = client.post("/v1/ask", json=body)
        assert actual.status_code == 200
        assert actual.json() == offline.post("/v1/ask", json=body).json()
        assert actual.json()["status"] == "ANSWERED"
        assert actual.json()["evidence"][0]["sample_count"] == (76 if bounds else 2180)


def test_diagnosis_matches_csv_including_utc_days_and_both_endpoints(client):
    offline = TestClient(create_app(rows=load_public_sample()))
    for bounds in ({}, {"startTime": "2016-01-17T18:00:00-05:00", "endTime": "2016-01-18T01:00:00Z"}):
        body = {"buildingId": BUILDING, **bounds}
        actual = client.post("/v1/diagnosis/report", json=body).json()
        assert actual == offline.post("/v1/diagnosis/report", json=body).json()
        assert actual["dataCoverage"]["matchedRowCount"] == (3 if bounds else 2180)
        assert actual["status"] == "ANSWERED"
        if bounds:
            assert [p["sample_count"] for p in actual["trend"]["points"]] == [1, 2]
        else:
            assert len(actual["anomalies"]["anomalies"]) == 75


def test_missing_data_constant_readings_and_single_sample(client):
    def diagnose(**body):
        return client.post("/v1/diagnosis/report", json=body).json()

    assert diagnose(buildingId="Unknown")["status"] == "BUILDING_NOT_FOUND"
    assert diagnose(startTime="2030-01-01")["status"] == "INSUFFICIENT_DATA"
    assert diagnose(buildingId="Other")["status"] == "INSUFFICIENT_DATA"
    assert diagnose(startTime="2016-01-03T23:00Z", endTime="2016-01-04T01:00Z")["status"] == "INSUFFICIENT_DATA"
    assert diagnose(endTime="2016-01-01T05:00:00Z")["dataCoverage"]["matchedRowCount"] == 1
    assert diagnose(focus="预测成本")["dataCoverage"]["matchedRowCount"] == 2180
    answer = client.post("/v1/ask", json={"question": "能耗异常", "building_id": "Other"}).json()
    assert answer["tool_calls"][0]["result"]["anomalies"] == []
    assert answer["evidence"][0]["baseline_mean_kwh"] == 900


def test_diagnosis_queries_share_a_snapshot_during_an_import(database):
    with psycopg.connect(database) as reader, psycopg.connect(database, autocommit=True) as writer:
        writer.execute("INSERT INTO energy_readings VALUES ('2016-01-01 00:00Z', 'Snapshot', 1, 12)")
        with read_snapshot(reader) as tools:
            assert tools.energy_trend("Snapshot")["evidence"]["sample_count"] == 1
            writer.execute("INSERT INTO energy_readings VALUES ('2016-01-01 01:00Z', 'Snapshot', 2, 14)")
            assert tools.locate_anomalies("Snapshot")["evidence"]["sample_count"] == 1
        with read_snapshot(reader) as tools:
            assert tools.weather_energy_correlation("Snapshot")["evidence"]["sample_count"] == 2


def test_drilldown_uses_utc_and_matches_offline_despite_local_database_timezone(client):
    offline = TestClient(create_app(rows=load_public_sample()))
    for day in ("2016-01-16", "2016-03-13", "2016-04-01"):
        params = {"building_id": BUILDING, "day": day}
        result = client.get("/v1/readings/day", params=params)
        assert result.status_code == 200
        assert result.json() == offline.get("/v1/readings/day", params=params).json()
    assert len(result.json()) == 4
    report = client.post("/v1/diagnosis/report", json={"buildingId": "Other", "startTime": "2016-03-01"})
    assert report.json()["status"] == "INSUFFICIENT_DATA"
