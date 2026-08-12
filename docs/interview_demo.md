# Building Energy AI MVP 面试演示

时长目标：3 分钟。它是个人复现 MVP，使用 Building Data Genome Project 2 v1.0 的单建筑 2016 Q1 公开子集，不接入原比赛数据或外部模型。

## 1. 启动并载入样本（约 1 分钟）

```bash
docker compose up -d --build
docker compose exec app python scripts/seed_data.py
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"查看该建筑的能耗趋势","building_id":"Panther_education_Misty"}'
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"定位该建筑的能耗异常","building_id":"Panther_education_Misty"}'
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"帮我推荐一部电影","building_id":"Panther_education_Misty"}'
docker compose exec app python scripts/export_trend.py --building-id Panther_education_Misty
docker compose exec app python scripts/run_tool_showcase.py
```

预期：三个回答分别展示趋势、异常和诚实的无法回答状态；响应明确含问题、路由决策、实际工具、参数、evidence 和（边界问题的）无法回答原因。CSV 命令直接输出由 `energy_trend` 计算的日聚合点；showcase 输出趋势、异常、天气/能耗关联三个工具结果，均不写入数据文件。

## 2. 查看可解释评测（约 1 分钟）

```bash
docker compose exec app python scripts/run_evaluation.py
docker compose exec app python scripts/run_evaluation.py --format markdown
docker compose down
```

预期：JSON 和 Markdown 都来自同一份固定评测；`standard_results` 的 20 题记录问题、预期工具、实际工具、通过状态、实际 evidence、证据字段和失败原因；`boundary_results` 的 3 题覆盖非能耗问题和未知建筑，返回诚实状态而非编造结论。报告同时给出 DOI、许可、2,180/2,184 join coverage 与缺失值计数。

## 3. 个人贡献说明（约 1 分钟）

我独立实现该个人复现 MVP 的 Python API、公开数据准备与 PostgreSQL 入库、趋势/异常/天气关联三个分析工具、工具优先路由和评测。它不是原比赛团队系统的源码恢复；没有 RAG、LLM、MCP、生产鉴权或真实园区节能验证。当前没有故障标签，75 个统计阈值超限点不是准确率或故障确诊。

可复现输出见 [`evidence/evaluation-v2.md`](evidence/evaluation-v2.md) 和 [`evidence/tool-trace-and-export-v1.md`](evidence/tool-trace-and-export-v1.md)。
