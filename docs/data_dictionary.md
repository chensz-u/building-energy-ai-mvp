# Energy MVP Data Dictionary

The production demo uses a normalized subset of Building Data Genome Project 2 v1.0 ([DOI 10.5281/zenodo.3887306](https://doi.org/10.5281/zenodo.3887306), CC BY 4.0). The pinned selection is `Panther_education_Misty`, site `Panther`, from `2016-01-01 00:00:00` through `2016-03-31 23:00:00`. Synthetic rows exist only inside tests.

| Output field | Unit | BDG2 source | Treatment |
| --- | --- | --- | --- |
| `observed_at` | UTC-like ISO-8601 | electricity `timestamp` | Written as `YYYY-MM-DDTHH:MM:SSZ`; BDG2 local-site timezone context is `US/Eastern`, so this normalization is for deterministic MVP processing and is not a timezone conversion. |
| `building_id` | identifier | electricity column / metadata `building_id` | Fixed to `Panther_education_Misty`; metadata validates site `Panther`. |
| `energy_kwh` | kWh per hourly interval | cleaned electricity value | Missing values are counted and excluded. Q1 missing count: 0. |
| `temperature_c` | degrees C | weather `airTemperature`, joined on site and timestamp | Missing values are counted and excluded. Q1 missing count: 4. |

The selected window has 2,184 hourly meter timestamps and 2,180 joined rows (99.82% join coverage). Energy ranges from 0.0 to 12.6424 kWh and temperature from 1.7 to 30.6 °C. Exact preparation evidence is in `data/bdg2_panther_education_misty_2016_q1_report.json`.

`locate_anomalies` flags readings above `mean + 1.5 * population standard deviation`. BDG2 does not provide ground-truth fault labels for this selected analysis, so anomaly counts are not false-positive/false-negative measurements or classification accuracy. Temperature correlation is descriptive, not causal. The single-building, single-quarter subset cannot support forecasts, savings claims, equipment diagnosis, control decisions, or production-performance claims.
