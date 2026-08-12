# Building Energy AI MVP (个人复现)

这是一个独立的、可运行的个人复现 MVP，用于展示建筑能耗数据如何经过 PostgreSQL 分析工具后，被一个工具优先的问答代理转换为带数据依据的回答。它**不是**原 `Building-Energy-Intelligent-MOS` 比赛项目的完整源码恢复，也不包含原比赛 PPT、视频、图片、私有/大规模数据或任何未公开材料。

## 问题与个人负责范围

我负责此仓库中的 Python MVP：公开数据子集准备、PostgreSQL 查询、三个可验证分析工具、工具优先问答 API 与固定评测集。原比赛材料中描述的 Java/React、RAG、MCP、鉴权、生产性能和 4,880 万条数据能力不在本仓库实现范围内，因此不作此类声明。

```text
BDG2 公开数据子集 -> PostgreSQL energy_readings -> 三个分析工具 -> ToolFirstAgent / Diagnosis Report -> 证据型 API 输出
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

默认数据是 Building Data Genome Project 2 v1.0 中 `Panther_education_Misty`（站点 `Panther`）的 2016 Q1 电表与站点气温联结子集，来源 DOI [`10.5281/zenodo.3887306`](https://doi.org/10.5281/zenodo.3887306)，许可为 CC BY 4.0。`data/bdg2_subset_manifest.json` 固定来源 URL、archive 大小/MD5、选择范围与 attribution；`scripts/prepare_bdg2_subset.py` 从被忽略的 archive 流式重建小 CSV 和缺失值报告。2,184 个 Q1 电表时点中联结 2,180 行，电表缺失 0、站点气温缺失 4。源墙钟时间按 `America/New_York` 转为 UTC；UTC 输出覆盖 `2016-01-01T05:00:00Z` 至 `2016-04-01T03:00:00Z`。详见 [`docs/data_dictionary.md`](docs/data_dictionary.md)。

## 启动与演示

```bash
docker compose up -d --build
docker compose exec app python scripts/seed_data.py
curl http://localhost:8081/health
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"查看该建筑的能耗趋势","building_id":"Panther_education_Misty"}'
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"定位该建筑的能耗异常","building_id":"Panther_education_Misty"}'
curl -X POST http://localhost:8081/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"帮我推荐一部电影","building_id":"Panther_education_Misty"}'
curl -X POST http://localhost:8081/v1/diagnosis/report \
  -H "Content-Type: application/json" \
  -d '{"buildingId":"Panther_education_Misty","startTime":"2016-01-01T05:00:00Z","endTime":"2016-04-01T03:00:00Z","focus":"综合诊断"}'
docker compose exec app python scripts/run_evaluation.py
docker compose exec app python scripts/run_evaluation.py --format markdown
docker compose exec app python scripts/export_trend.py --building-id Panther_education_Misty
docker compose exec app python scripts/run_tool_showcase.py
docker compose exec app python scripts/run_diagnosis_evaluation.py --format markdown
docker compose exec app python scripts/run_interview_demo.py --format markdown
docker compose down
```

`seed_data.py` 会先执行幂等的 `sql/migration.sql`：移除旧版三个未使用 HVAC 列、把能耗精度升级为 `NUMERIC(12,4)`，并只清理已知人工演示建筑 `B-01/B-02/B-03`，不会清空其他建筑。已有 PostgreSQL volume 可直接再次运行 seed 完成升级；若只是一次性本地 demo 且不需保留 volume 数据，也可先运行 `docker compose down -v` 再重建。

3 分钟演示：先后提问趋势、异常和非能耗问题；每个 API 响应都会展示 `question`、`route_decision`、`actual_tool`、`tool_arguments`、evidence 和（如适用）`unable_to_answer_reason`。随后调用 `/v1/diagnosis/report`，查看同一报告中的三个实际工具、统计阈值、相关性证据和 `reportId`。最后运行 25 条固定评测，确认 20 条标准题、3 条边界题和 2 条综合诊断题的工具/证据约束，并用 `run_tool_showcase.py` 和 `export_trend.py` 查看三个真实工具结果与趋势 CSV。API 仅分析，不控制设备或生成节能承诺。

## 验证口径

```bash
python -m pytest -q
docker compose config --quiet
python scripts/run_fixture_evaluation.py --format json
python scripts/run_fixture_evaluation.py --format markdown
```

`evaluation/questions_v1.jsonl` 包含 20 条工具路由问题，`evaluation/boundary_questions_v1.jsonl` 包含 3 条边界问题。`scripts/run_evaluation.py` 从 PostgreSQL 读取公开子集，`run_fixture_evaluation.py` 直接读取同一份提交的规范化 CSV。报告记录 DOI/许可、join coverage、缺失值、统计阈值、问题、实际工具与 evidence。BDG2 未提供本任务所需的故障真值标签，因此不报告 false-positive/false-negative 案例或分类准确率；固定题通过率也不被解释为模型准确率、节能效果或生产性能指标。

完整面试演示步骤见 [`docs/interview_demo.md`](docs/interview_demo.md)，本轮公开数据来源、确定性哈希、缺失值和真实工具统计见 [`docs/evidence/public-data-closeout-v1.md`](docs/evidence/public-data-closeout-v1.md)。历史容器评测文档保留作旧版本证据，不代表当前公开子集。CI 的 JSON/Markdown 证据可在 [Energy MVP CI](https://github.com/chenyi-c/building-energy-ai-mvp/actions/workflows/ci.yml) 的 `energy-evaluation-evidence` artifact 下载。开源参考、许可证与未复制声明见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

### 60 秒面试讲解

1. 这是个人复现 MVP，不是原比赛团队系统；我负责 Python API、BDG2 公开子集准备与入库、三个分析工具、工具优先路由和评测。
2. 对“定位异常”这类问题，路由先选择 `locate_anomalies`，响应明确展示查询的 `building_id`、统计阈值方法、实际 evidence 字段和计算结果，再给出带边界提示的回答。
3. 用固定 25 题评测说明工具调用与证据链已被验证，其中 2 条题强制串联三个工具；`run_interview_demo.py` 则在 60 秒内展示趋势、异常和不能回答的边界，并明确显示工具参数、证据字段和数据时间范围。趋势 CSV 与 Markdown 诊断报告只是已有聚合的可检查导出，不代表真实园区节能效果或生产性能。

## 限制与后续

- 子集只含一个公开建筑的一个季度，不能外推到其他建筑、园区或季节。
- 温度与能耗相关性不等于因果关系；当前 MVP 不提供未来预测、成本节省估算或控制策略。
- 异常规则是无监督统计阈值；没有故障标签，不能据此声称检出准确率，需要由领域人员结合季节、工况与设备状态校准。
- 当前没有 RAG、LLM、MCP、前端或生产鉴权实现；这些都不应写入简历成果。

