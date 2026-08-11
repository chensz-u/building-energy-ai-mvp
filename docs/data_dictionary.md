# Energy MVP Data Dictionary

This repository only uses the small artificial sample in `data/energy_readings_sample.csv`. It is not derived from a real park, building, or competition dataset.

| Field | Unit | Meaning | Validation and missing-value treatment |
| --- | --- | --- | --- |
| `observed_at` | UTC ISO-8601 | Sample observation time | Required for time coverage and aggregation. Missing rows are excluded before analysis; the checked sample contains none. |
| `building_id` | identifier | Virtual building label such as `B-01` | Required for tool filtering. It is not a real site identifier. |
| `energy_kwh` | kWh | Artificial interval energy reading | Required for trend, anomaly and correlation calculations. |
| `temperature_c` | degC | Artificial outdoor temperature proxy | Required for the Pearson correlation tool. |
| `hvac_energy_kwh` | kWh | Artificial HVAC interval reading | Included as context only; current three-tool demo does not estimate savings. |
| `supply_temp_c` | degC | Artificial HVAC supply temperature | Context field for future bounded COP analysis. |
| `return_temp_c` | degC | Artificial HVAC return temperature | Context field for future bounded COP analysis. |

The sample covers `2024-07-01T08:00:00Z` through `2024-07-03T10:00:00Z`. One deliberately elevated `B-01` reading is retained so `locate_anomalies` can demonstrate its deterministic `mean + 1.5 * population standard deviation` rule. This is a demonstration condition, not a real fault label.

`dataCoverage` in diagnosis responses reports the requested range, matching row count and matched data time range. The trend, anomaly and weather tools also return their own `data_time_range` evidence. Correlation describes this small artificial sample only and does not establish causality.
