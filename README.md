# Building Energy AI MVP

给定一栋建筑和一段时间，查询用电趋势、找出高读数，并查看气温与用电量的关联。每次回答都返回实际调用的工具、筛选条件和计算依据。项目采用 Python、FastAPI 和 PostgreSQL，离线演示直接读取仓库中的公开数据子集。

[数据来源与处理记录](docs/evidence/public-data-closeout-v1.md) · [三个分析工具](app/tools.py) · [诊断服务](app/diagnosis.py) · [持续集成](https://github.com/chensz-u/building-energy-ai-mvp/actions/workflows/ci.yml)

## 先看一个结果

**2016 年第一季度，`Panther_education_Misty` 有多少个小时的电表读数偏高？**

2,184 个小时中，4 个时点缺少气温。保留能与气温匹配的 2,180 条电表读数后，按均值加 1.5 倍总体标准差计算阈值，得到约 1.99 kWh。**75 条读数超过阈值**，值得回看相应时段的用电情况。样本没有设备故障标签，无法据此判断故障数量。

| 统计项 | 演示结果 |
| --- | ---: |
| 联结后的读数合计 | 461.5294 kWh |
| UTC 日聚合点 | 92 |
| 缺少气温的时点 | 4 |
| 超过统计阈值的读数 | 75 |

原始记录以纽约当地时间划分季度，转换为 UTC 后覆盖 1 月 1 日至 4 月 1 日，因此日聚合包含首尾两个不完整的 UTC 日期。

## 离线复现

在仓库根目录、Python 3.11 虚拟环境中执行。仓库已包含[处理后的 CSV](data/bdg2_panther_education_misty_2016_q1.csv)，无需数据库、模型密钥或完整数据压缩包。

```sh
python -m pip install -r requirements.txt
python scripts/run_interview_demo.py --format markdown
python scripts/run_fixture_evaluation.py --format markdown
python scripts/run_diagnosis_evaluation.py --format markdown
python -m pytest -q
```

固定评测包括 20 个常规问题、3 个边界问题和 2 个组合诊断案例。检查的内容包括选择的工具、查询参数、返回依据和数据不足时的答复。它衡量程序是否按预期执行，不能估计故障识别准确率。

## 使用 PostgreSQL 和 HTTP 接口

```sh
docker compose up -d --build
docker compose exec app python scripts/seed_data.py
curl http://localhost:8081/health
```

在 [API 文档](http://localhost:8081/docs) 中选择接口并提交下列 JSON。

**单项查询**　`POST /v1/ask`

```json
{"building_id":"Panther_education_Misty","question":"定位该建筑的能耗异常"}
```

检查回复中的工具名、参数、阈值和时间范围。还可以尝试“查看该建筑的能耗趋势”或“帮我推荐一部电影”，比较正常查询与超出范围的问题。

**综合诊断**　`POST /v1/diagnosis/report`

```json
{
  "buildingId": "Panther_education_Misty",
  "startTime": "2016-01-01T05:00:00Z",
  "endTime": "2016-04-01T03:00:00Z",
  "focus": "综合诊断"
}
```

同一份报告包含三个工具的调用记录、分项依据和报告编号。摘要只使用这次查询的计算结果。

| 工具 | 计算方式 | 可复核字段 |
| --- | --- | --- |
| `energy_trend` | 按 UTC 日期汇总 | 样本数、总用电量、每日读数 |
| `locate_anomalies` | 均值与总体标准差 | 基线、阈值、超过阈值的时刻 |
| `weather_energy_correlation` | Pearson 相关系数 | 配对样本数、气温范围、用电量范围 |

```sh
docker compose exec app python scripts/run_evaluation.py --format markdown
docker compose exec app python scripts/export_trend.py --building-id Panther_education_Misty
docker compose exec app python scripts/run_tool_showcase.py
docker compose down
```

**已有数据库的升级**　[导入脚本](scripts/seed_data.py)会执行[迁移 SQL](sql/migration.sql)，移除旧版三个未使用的 HVAC 列，将能耗字段升级为四位小数，并清理旧演示建筑 `B-01`、`B-02` 和 `B-03` 的样例记录。请在本项目的演示数据库上执行。

## 数据与适用范围

数据来自 Miller 等人的 [Building Data Genome Project 2 v1.0](https://doi.org/10.5281/zenodo.3887306)，按 CC BY 4.0 使用。本项目选择 Panther 站点的一栋建筑，将电表与气温按时点联结，并把 `America/New_York` 时间转换为 UTC。可通过[来源清单](data/bdg2_subset_manifest.json)、[处理脚本](scripts/prepare_bdg2_subset.py)和[缺失值报告](data/bdg2_panther_education_misty_2016_q1_report.json)核对处理过程。

这是个人复现的分析后端。问答由确定性规则选择工具，无需大模型。气温相关性只描述该建筑在选定时段的统计关系，不能直接推断原因、预测节能收益或控制设备。

[数据字典](docs/data_dictionary.md) · [演示步骤](docs/interview_demo.md) · [第三方资料与许可](THIRD_PARTY_NOTICES.md)
