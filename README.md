# Building Energy AI MVP (个人复现)

这是一个独立的、可运行的个人复现 MVP，用于展示建筑能耗数据如何经过 PostgreSQL 分析工具后，被一个工具优先的问答代理转换为带数据依据的回答。它**不是**原 `Building-Energy-Intelligent-MOS` 比赛项目的完整源码恢复，也不包含原比赛 PPT、视频、图片、私有/大规模数据或任何未公开材料。

## 问题与个人负责范围

我负责此仓库中的 Python MVP：脱敏小样本入库、PostgreSQL 查询、三个可验证分析工具、工具优先问答 API 与固定评测集。原比赛材料中描述的 Java/React、RAG、MCP、鉴权、生产性能和 4,880 万条数据能力不在本仓库实现范围内，因此不作此类声明。

```text
脱敏 CSV -> PostgreSQL energy_readings -> 三个分析工具 -> ToolFirstAgent / Diagnosis Report -> 证据型 API 输出
```

## 可运行能力

| 工具 | 实际计算 | 结果证据 |
| --- | --- | --- |
| `energy_trend` | 按日聚合能耗 | 样本数、总 kWh、日聚合点 |
| `locate_anomalies` | 均值 + 1.5 倍总体标准差阈值定位高值 | 基线均值、阈值、异常时刻 |
| `weather_energy_correlation` | 温度与能耗 Pearson 相关系数 | 样本数、温度/能耗取值范围 |

问答路由会先执行以上其中一个工具，再返回实际 `tool_calls`、`query_conditions`、`evidence_fields` 和 `evidence`。它是确定性的工具优先路由，不使用 LLM、RAG 或 MCP。

`POST /v1/diagnosis/report` 是本轮新增的综合诊断闭环：对一个建筑和可选时间范围依次运行趋势聚合、异常定位和温度/能耗关联，返回实际工具列表、参数、每项证据、报告 ID 和仅由这些结果拼接的摘要。若时间范围没有数据、样本不足或问题要求预测/成本结论，会明确说明不能回答。

## 数据说明

`data/energy_readings_sample.csv` 是小规模人工构造的脱敏演示数据，仅用于复现实验和接口演示；与比赛材料提到的原始大规模数据没有派生关系。字段、单位、时间范围、缺失值处理和人工构造异常规则见 [`docs/data_dictionary.md`](docs/data_dictionary.md)。每次诊断同时返回 `dataCoverage`，工具证据带 `data_time_range`，避免把超出当前样本的结论写得像事实。

## 启动与演示

```bash
docker compose up -d --build
docker compose exec app python scripts/seed_data.py
curl http://localhost:8081/health
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"查看 B-01 的能耗趋势","building_id":"B-01"}'
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"定位 B-01 的能耗异常","building_id":"B-01"}'
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"帮我推荐一部电影","building_id":"B-01"}'
curl -X POST http://localhost:8081/v1/diagnosis/report \
  -H "Content-Type: application/json" \
  -d '{"buildingId":"B-01","startTime":"2024-07-01T00:00:00Z","endTime":"2024-07-03T23:59:59Z","focus":"综合诊断"}'
docker compose exec app python scripts/run_evaluation.py
docker compose exec app python scripts/run_evaluation.py --format markdown
docker compose exec app python scripts/export_trend.py --building-id B-01
docker compose exec app python scripts/run_tool_showcase.py
docker compose exec app python scripts/run_diagnosis_evaluation.py --format markdown
docker compose exec app python scripts/run_interview_demo.py --format markdown
docker compose down
```

3 分钟演示：先后提问趋势、异常和非能耗问题；每个 API 响应都会展示 `question`、`route_decision`、`actual_tool`、`tool_arguments`、evidence 和（如适用）`unable_to_answer_reason`。随后调用 `/v1/diagnosis/report`，查看同一报告中的三个实际工具、统计阈值、相关性证据和 `reportId`。最后运行 25 条固定评测，确认 20 条标准题、3 条边界题和 2 条综合诊断题的工具/证据约束，并用 `run_tool_showcase.py` 和 `export_trend.py` 查看三个真实工具结果与趋势 CSV。API 仅分析，不控制设备或生成节能承诺。

## 验证口径

```bash
python -m pytest -q
docker compose config --quiet
python scripts/run_fixture_evaluation.py --format json
python scripts/run_fixture_evaluation.py --format markdown
```

`evaluation/questions_v1.jsonl` 包含 20 条工具路由问题，`evaluation/boundary_questions_v1.jsonl` 包含 3 条边界问题。`scripts/run_evaluation.py` 每次从 PostgreSQL 小样本读取数据并在标准输出生成 JSON 或 Markdown 报告，不写入数据库或仓库；报告记录问题、预期工具、实际工具、通过状态、实际 evidence、关键证据字段和失败原因。`run_fixture_evaluation.py` 使用同一份人工构造 CSV，不依赖 PostgreSQL，供 CI 重复生成相同报告。`run_diagnosis_evaluation.py` 在同一人工构造 CSV 上固定生成 25 条 JSON/Markdown 约束报告。它们不被解释为模型准确率、节能效果或生产性能指标。

完整面试演示步骤见 [`docs/interview_demo.md`](docs/interview_demo.md)，最近一次容器评测、工具/CSV、固定评测和综合诊断终端证据见 [`docs/evidence/evaluation-v2.md`](docs/evidence/evaluation-v2.md)、[`docs/evidence/tool-trace-and-export-v1.md`](docs/evidence/tool-trace-and-export-v1.md)、[`docs/evidence/fixed-evaluation-v3.md`](docs/evidence/fixed-evaluation-v3.md)、[`docs/evidence/diagnosis-evaluation-v1.md`](docs/evidence/diagnosis-evaluation-v1.md) 和 [`docs/evidence/interview-demo-v1.md`](docs/evidence/interview-demo-v1.md)。CI 的 JSON/Markdown 证据可在 [Energy MVP CI](https://github.com/chenyi-c/building-energy-ai-mvp/actions/workflows/ci.yml) 的 `energy-evaluation-evidence` artifact 下载。开源参考、许可证与未复制声明见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

### 60 秒面试讲解

1. 这是个人复现 MVP，不是原比赛团队系统；我负责 Python API、PostgreSQL 小样本入库、三个分析工具、工具优先路由和评测，数据仅为小规模脱敏/人工构造样本。
2. 对“定位异常”这类问题，路由先选择 `locate_anomalies`，响应明确展示查询的 `building_id`、统计阈值方法、实际 evidence 字段和计算结果，再给出带边界提示的回答。
3. 用固定 25 题评测说明工具调用与证据链已被验证，其中 2 条题强制串联三个工具；`run_interview_demo.py` 则在 60 秒内展示趋势、异常和不能回答的边界，并明确显示工具参数、证据字段和数据时间范围。趋势 CSV 与 Markdown 诊断报告只是已有聚合的可检查导出，不代表真实园区节能效果或生产性能。

## 限制与后续

- 样本量很小，只用于复现工具调用与证据链，不能外推到真实园区。
- 温度与能耗相关性不等于因果关系；当前 MVP 不提供未来预测、成本节省估算或控制策略。
- 异常规则是演示用统计阈值，需要由领域人员结合季节、工况与设备状态校准。
- 当前没有 RAG、LLM、MCP、前端或生产鉴权实现；这些都不应写入简历成果。

