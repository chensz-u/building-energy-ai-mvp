# 能源 MVP 固定评测与路由终端证据

执行时间：2026-08-09。所有命令只使用仓库内人工构造、脱敏样本；容器验证后已关闭，未提交运行时数据库或输出文件。

```bash
python scripts/run_fixture_evaluation.py --format markdown
docker compose up -d --build
docker compose exec -T app python scripts/seed_data.py
docker compose exec -T app python scripts/run_evaluation.py --format markdown
docker compose exec -T app python scripts/run_tool_showcase.py
docker compose down
```

实际固定评测摘要：

```text
Standard questions: 20
Standard failures: 0
Boundary questions: 3
Boundary failures: 0
```

实际 API 路由摘要：

```text
trend: status=ANSWERED, route=trend_default, tool=energy_trend
anomaly: status=ANSWERED, route=anomaly_keywords, tool=locate_anomalies
unsupported: status=UNSUPPORTED_QUESTION, route=unsupported_question,
             tool=None, unable=question_is_outside_energy_analysis_scope
```

三个工具实际返回的 evidence 字段：

```text
energy_trend: sample_count, total_energy_kwh
locate_anomalies: baseline_mean_kwh, sample_count, threshold_kwh
weather_energy_correlation: energy_range_kwh, sample_count, temperature_range_c
```

该证据只验证小样本下的工具路由、数据依据和边界处理，不代表模型准确率、真实园区效果、节能收益或生产性能。
