# 工具调用与趋势导出终端证据

执行时间：2026-08-09。以下命令只使用仓库中的人工构造、脱敏小样本；Compose 容器在验证后已关闭，未提交 PostgreSQL volume 或运行时结果。

```bash
docker compose up -d --build
docker compose exec -T app python scripts/seed_data.py
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"定位 B-01 的能耗异常","building_id":"B-01"}'
docker compose exec -T app python scripts/export_trend.py --building-id B-01
docker compose down
```

实际 API 输出中的可解释部分：

```json
{
  "status": "ANSWERED",
  "tool_name": "locate_anomalies",
  "query_conditions": {
    "building_id": "B-01",
    "threshold": "mean_plus_1.5_population_std"
  },
  "evidence_fields": ["baseline_mean_kwh", "sample_count", "threshold_kwh"],
  "evidence": {
    "sample_count": 9,
    "baseline_mean_kwh": 48.89,
    "threshold_kwh": 65.66
  }
}
```

实际 CSV 标准输出：

```csv
date,energy_kwh,sample_count
2024-07-01,129.0,3
2024-07-02,171.0,3
2024-07-03,140.0,3
```

这只证明小样本上的工具调用、证据返回与可检查导出，不代表真实园区数据效果、节能效果或生产性能。
