# Building Energy AI MVP 面试演示

时长目标：3 分钟。它是个人复现 MVP，使用 13 条人工构造、脱敏样本，不接入原比赛数据或外部模型。

## 1. 启动并载入样本（约 1 分钟）

```bash
docker compose up -d --build
docker compose exec app python scripts/seed_data.py
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"定位 B-01 的能耗异常","building_id":"B-01"}'
docker compose exec app python scripts/export_trend.py --building-id B-01
```

预期：回答报告检测到的异常条数，并返回 `locate_anomalies` 工具调用、查询条件、evidence 字段、样本数、基线均值和阈值证据。CSV 命令直接输出由 `energy_trend` 计算的日聚合点，不写入数据文件。

## 2. 查看可解释评测（约 1 分钟）

```bash
docker compose exec app python scripts/run_evaluation.py
docker compose down
```

预期：`standard_results` 的 20 题记录问题、预期工具、实际工具、通过状态、实际 evidence、证据字段和失败原因；`boundary_results` 的 3 题分别是非能耗问题、未知建筑和样本不足，返回诚实状态而非编造结论。

## 3. 个人贡献说明（约 1 分钟）

我独立实现该个人复现 MVP 的 Python API、PostgreSQL 样例入库、趋势/异常/天气关联三个分析工具、工具优先路由和评测。它不是原比赛团队系统的源码恢复；没有 RAG、LLM、MCP、生产鉴权或真实园区节能验证。

可复现输出见 [`evidence/evaluation-v2.md`](evidence/evaluation-v2.md) 和 [`evidence/tool-trace-and-export-v1.md`](evidence/tool-trace-and-export-v1.md)。
