from decimal import Decimal

from app.sample_data import PUBLIC_SAMPLE_PATH, load_public_sample, summarize_normalized_rows


def test_public_sample_uses_only_the_four_analysis_fields() -> None:
    rows = load_public_sample()

    assert PUBLIC_SAMPLE_PATH.name == "bdg2_panther_education_misty_2016_q1.csv"
    assert len(rows) == 2180
    assert set(rows[0]) == {"timestamp", "building_id", "energy_kwh", "temperature_c"}
    assert {row["building_id"] for row in rows} == {"Panther_education_Misty"}


def test_csv_and_database_seed_share_normalized_row_count_and_total() -> None:
    summary = summarize_normalized_rows(load_public_sample())

    assert summary == {"row_count": 2180, "total_energy_kwh": Decimal("461.5294")}
