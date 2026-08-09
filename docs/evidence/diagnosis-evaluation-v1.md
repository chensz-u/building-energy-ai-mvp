# Energy Diagnosis Terminal Evidence

Commands actually run using the project container image:

```text
docker compose build app
docker run --rm --mount "type=bind,source=<repo>,target=/workspace" -w /workspace codex-explainable-evaluation-ci-app python -m pytest -q
docker run --rm codex-explainable-evaluation-ci-app python scripts/run_diagnosis_evaluation.py --format markdown
```

Observed output:

```text
..........                                                               [100%]
10 passed in 1.08s

# Energy Diagnosis Evaluation

- Cases: 25
- Failed constraints: 0
- Covers 20 core routes, 3 honest boundary responses, and 2 three-tool diagnosis reports.
- This is a deterministic small-sample constraint replay, not an accuracy, energy-saving, or production-performance metric.
```

All inputs come from the checked-in artificial sample. The report contains no PostgreSQL volume, real building data, PPT, or private material.

Compose API smoke output after `docker compose up -d --build`, `docker compose exec -T app python scripts/seed_data.py`, and the documented `POST /v1/diagnosis/report` request:

```text
status: ANSWERED
reportId: diag-35f28ee25247e71d
summary: B-01 total 311.0 kWh across 6 samples; 1 readings exceed the 70.87 kWh threshold; temperature-energy correlation is 0.4577.
actualTools: [energy_trend, locate_anomalies, weather_energy_correlation]
trend.evidence: {sample_count: 6, total_energy_kwh: 311.0}
anomalies.evidence: {sample_count: 6, baseline_mean_kwh: 51.83, threshold_kwh: 70.87}
weatherCorrelation.evidence: {sample_count: 6, temperature_range_c: [28.0, 32.0], energy_range_kwh: [44.0, 80.0]}
```

The values above are from the artificial B-01 fixture only and are not claims about a physical building.
