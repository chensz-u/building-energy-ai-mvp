# Energy MVP Interview Demo Evidence

Command executed in the project Docker image:

```bash
docker run --rm energy-mvp-local-test python scripts/run_interview_demo.py --format markdown
```

Observed output excerpt:

```text
trend
- status / tool: ANSWERED / energy_trend
- evidence: {'sample_count': 9, 'total_energy_kwh': 440.0, 'data_time_range': {'start': '2024-07-01T08:00:00Z', 'end': '2024-07-03T10:00:00Z'}}

anomaly
- status / tool: ANSWERED / locate_anomalies
- evidence: {'sample_count': 9, 'baseline_mean_kwh': 48.89, 'threshold_kwh': 65.66, 'data_time_range': {'start': '2024-07-01T08:00:00Z', 'end': '2024-07-03T10:00:00Z'}}

boundary
- status / tool: UNSUPPORTED_QUESTION / none
- unable reason: question_is_outside_energy_analysis_scope
```

The output comes from artificial sample rows and fixed tool routing. It is not a forecast, real-site diagnosis, causality finding, or energy-saving claim.
