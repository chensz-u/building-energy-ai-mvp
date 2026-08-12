# Energy MVP Data Dictionary

The production demo uses a normalized subset of Building Data Genome Project 2 v1.0 ([DOI 10.5281/zenodo.3887306](https://doi.org/10.5281/zenodo.3887306), CC BY 4.0). The pinned selection is `Panther_education_Misty`, site `Panther`, from `2016-01-01 00:00:00` through `2016-03-31 23:00:00`. Synthetic rows exist only inside tests.

| Output field | Unit | BDG2 source | Treatment |
| --- | --- | --- | --- |
| `observed_at` | UTC ISO-8601 | electricity `timestamp` | Source wall time (`US/Eastern` metadata) is localized with `zoneinfo.ZoneInfo("America/New_York")` and converted to UTC `Z`. |
| `building_id` | identifier | electricity column / metadata `building_id` | Fixed to `Panther_education_Misty`; metadata validates site `Panther`. |
| `energy_kwh` | kWh per hourly interval | cleaned electricity value | Missing values are counted and excluded. Q1 missing count: 0. |
| `temperature_c` | degrees C | weather `airTemperature`, joined on site and timestamp | Missing values are counted and excluded. Q1 missing count: 4. |

The selected local-time window has 2,184 hourly meter timestamps and 2,180 joined rows (99.82% join coverage). UTC output covers `2016-01-01T05:00:00Z` through `2016-04-01T03:00:00Z`. Ambiguous fall-back wall times deterministically use the earlier UTC instant (`fold=0`); nonexistent spring-forward wall times are rejected if they reach the joined output. In this Q1 selection the nonexistent meter hour has no weather match and is already counted among the four missing-temperature rows. Duplicate selected meter/weather timestamps and duplicate normalized UTC timestamps are rejected. NaN/Inf values are non-usable and counted as missing. Energy ranges from 0.0 to 12.6424 kWh and temperature from 1.7 to 30.6 °C. Energy is normalized to four decimal places for both CSV loading and PostgreSQL `NUMERIC(12,4)` seeding. Exact preparation evidence is in `data/bdg2_panther_education_misty_2016_q1_report.json`.

`locate_anomalies` flags readings above `mean + 1.5 * population standard deviation`. BDG2 does not provide ground-truth fault labels for this selected analysis, so anomaly counts are not false-positive/false-negative measurements or classification accuracy. Temperature correlation is descriptive, not causal. The single-building, single-quarter subset cannot support forecasts, savings claims, equipment diagnosis, control decisions, or production-performance claims.
