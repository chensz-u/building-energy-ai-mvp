# Public-data Closeout Evidence

Generated from the pinned Building Data Genome Project 2 v1.0 archive on 2026-08-12.

- Source: [DOI 10.5281/zenodo.3887306](https://doi.org/10.5281/zenodo.3887306), CC BY 4.0.
- Archive: 595,266,464 bytes; MD5 `44393dc4cf61e84dec105e955368c890`.
- Selection: `Panther_education_Misty`, site `Panther`, 2016 Q1.
- Preparation: 17,544 raw meter timestamps in the full cleaned file; 2,184 selected Q1 timestamps; 2,180 joined output rows; missing energy 0; missing temperature 4.
- Observed ranges: energy 0.0–12.6424 kWh; air temperature 1.7–30.6 °C.
- Determinism: repeated preparation produced identical CSV SHA-256 `825454471d5de22db9e8df4b0c00cba125b4cb125edc91bad4e83ebb0a1149e4` and report SHA-256 `7ba0f74f906f88dc0207bdd86c06d75cf6bc9466128aebab3adcf7d590190ca6`.
- Fixed evaluation: 20 standard questions, 0 constraint failures; 3 boundary questions, 0 constraint failures.
- Interview replay: 2,180 samples, 461.53 kWh summed interval readings, 75 readings above the 1.99 kWh rule threshold, 91 daily aggregates.

These are reproducibility and rule-execution observations. The selected data has no ground-truth fault labels for this task, so false-positive/false-negative examples and classification accuracy are unavailable. The anomaly count is not a fault diagnosis, correlation is not causation, and none of these values demonstrates savings, forecasting, control, or production performance. The implementation is deterministic tool-first Python; it does not use an LLM, RAG, or MCP.
