# Building Energy AI MVP (个人复现)

这是一个独立的、可运行的个人复现 MVP，用于展示建筑能耗数据如何经过 PostgreSQL 分析工具后，被一个工具优先的问答代理转换为带数据依据的回答。它**不是**原 `Building-Energy-Intelligent-MOS` 比赛项目的完整源码恢复，也不包含原比赛 PPT、视频、图片、私有/大规模数据或任何未公开材料。

## 问题与个人负责范围

我负责此仓库中的 Python MVP：脱敏小样本入库、PostgreSQL 查询、三个可验证分析工具、工具优先问答 API 与固定评测集。原比赛材料中描述的 Java/React、RAG、MCP、鉴权、生产性能和 4,880 万条数据能力不在本仓库实现范围内，因此不作此类声明。

```text
脱敏 CSV -> PostgreSQL energy_readings -> 三个分析工具 -> ToolFirstAgent -> /v1/ask（回答 + 工具调用 + 证据）
```

## 可运行能力

| 工具 | 实际计算 | 结果证据 |
| --- | --- | --- |
| `energy_trend` | 按日聚合能耗 | 样本数、总 kWh、日聚合点 |
| `locate_anomalies` | 均值 + 1.5 倍总体标准差阈值定位高值 | 基线均值、阈值、异常时刻 |
| `weather_energy_correlation` | 温度与能耗 Pearson 相关系数 | 样本数、温度/能耗取值范围 |

问答路由会先执行以上其中一个工具，再返回实际 `tool_calls`、`query_conditions`、`evidence_fields` 和 `evidence`。它是确定性的工具优先路由，不使用 LLM、RAG 或 MCP。

## 数据说明

`data/energy_readings_sample.csv` 是 12 条人工构造的脱敏演示数据（两栋虚拟建筑、三天小时级读数），仅用于复现实验和接口演示；与比赛材料提到的原始大规模数据没有派生关系。

## 启动与演示

```bash
docker compose up -d --build
docker compose exec app python scripts/seed_data.py
curl http://localhost:8081/health
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"定位 B-01 的能耗异常","building_id":"B-01"}'
docker compose exec app python scripts/run_evaluation.py
docker compose exec app python scripts/export_trend.py --building-id B-01
docker compose down
```

3 分钟演示：先运行上述命令；API 回答会展示实际工具、查询条件和 evidence 字段。查看 `standard_results` 中每题的问题、预期工具、实际工具、是否通过、实际 evidence 和失败原因；再查看 `boundary_results`，确认非能耗问题、未知建筑和数据不足分别返回 `UNSUPPORTED_QUESTION`、`BUILDING_NOT_FOUND`、`INSUFFICIENT_DATA`，且不带伪造证据。最后用 `export_trend.py` 查看由 `energy_trend` 结果生成的终端 CSV。API 仅分析，不控制设备或生成节能承诺。

## 验证口径

```bash
python -m pytest -q
docker compose config --quiet
```

`evaluation/questions_v1.jsonl` 包含 20 条工具路由问题，`evaluation/boundary_questions_v1.jsonl` 包含 3 条边界问题。`scripts/run_evaluation.py` 每次从 PostgreSQL 小样本读取数据并在标准输出生成结构化报告，不写入数据库或仓库；报告记录问题、预期工具、实际工具、通过状态、实际 evidence、关键证据字段和失败原因。它不被解释为模型准确率、节能效果或生产性能指标。

完整面试演示步骤见 [`docs/interview_demo.md`](docs/interview_demo.md)，最近一次容器评测与工具/CSV 终端证据见 [`docs/evidence/evaluation-v2.md`](docs/evidence/evaluation-v2.md) 和 [`docs/evidence/tool-trace-and-export-v1.md`](docs/evidence/tool-trace-and-export-v1.md)。

### 60 秒面试讲解

1. 这是个人复现 MVP，不是原比赛团队系统；我负责 Python API、PostgreSQL 小样本入库、三个分析工具、工具优先路由和评测，数据仅为小规模脱敏/人工构造样本。
2. 对“定位异常”这类问题，路由先选择 `locate_anomalies`，响应明确展示查询的 `building_id`、统计阈值方法、实际 evidence 字段和计算结果，再给出带边界提示的回答。
3. 用固定 20 题评测和 3 个边界问题说明工具调用与证据链已被验证；趋势 CSV 只是已有聚合结果的可检查导出，不代表真实园区节能效果或生产性能。

## 限制与后续

- 样本量很小，只用于复现工具调用与证据链，不能外推到真实园区。
- 异常规则是演示用统计阈值，需要由领域人员结合季节、工况与设备状态校准。
- 当前没有 RAG、LLM、MCP、前端或生产鉴权实现；这些都不应写入简历成果。

