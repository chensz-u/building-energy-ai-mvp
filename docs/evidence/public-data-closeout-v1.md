# Public-data Closeout Evidence

Generated from the pinned Building Data Genome Project 2 v1.0 archive on 2026-08-12.

- Source: [DOI 10.5281/zenodo.3887306](https://doi.org/10.5281/zenodo.3887306), CC BY 4.0.
- Archive: 595,266,464 bytes; MD5 `44393dc4cf61e84dec105e955368c890`.
- Selection: `Panther_education_Misty`, site `Panther`, 2016 Q1.
- Preparation: 17,544 raw meter timestamps in the full cleaned file; 2,184 selected Q1 timestamps; 2,180 joined output rows; missing energy 0; missing temperature 4.
- Time normalization: `America/New_York` wall time to UTC; output range `2016-01-01T05:00:00Z`–`2016-04-01T03:00:00Z`; ambiguous times use the earlier instant (`fold=0`) and joined nonexistent times are rejected.
- Observed ranges: energy 0.0–12.6424 kWh; air temperature 1.7–30.6 °C.
- CSV/database parity: both paths use the same four-decimal normalization; 2,180 rows total exactly 461.5294 kWh.
- Determinism: repeated preparation produced identical CSV SHA-256 `34f48319f989e3756690bfc39d6dc6628a776eabb39d6693565f3659b44e530b` and report SHA-256 `82974f8829de857ba528b90796e757447dae367a8ac695799abbe39e4d7651e4`.
- Fixed evaluation: 20 standard questions, 0 constraint failures; 3 boundary questions, 0 constraint failures.
- Interview replay: 2,180 samples, 461.53 kWh summed interval readings, 75 readings above the 1.99 kWh rule threshold, 92 UTC daily aggregates.

These are reproducibility and rule-execution observations. The selected data has no ground-truth fault labels for this task, so false-positive/false-negative examples and classification accuracy are unavailable. The anomaly count is not a fault diagnosis, correlation is not causation, and none of these values demonstrates savings, forecasting, control, or production performance. The implementation is deterministic tool-first Python; it does not use an LLM, RAG, or MCP.
