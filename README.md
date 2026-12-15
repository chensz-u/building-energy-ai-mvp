# Building Energy AI MVP

给定一栋建筑和一段时间，查询用电趋势、找出高读数，并查看气温与用电量的关联。每次回答都返回实际调用的工具、筛选条件和计算依据。项目采用 Python、FastAPI 和 PostgreSQL，离线演示直接读取仓库中的公开数据子集。

[下载离线交互报告](docs/demo/Building-Energy.html) · [查看数据来源](docs/evidence/public-data-closeout-v1.md) · [数据库实测](docs/evidence/postgres-queries.md)

在 GitHub 文件页点击 **Download raw file**，用浏览器打开下载的 HTML。报告内含公开样本和图表，无需联网或安装依赖。

![建筑用电分析页，按日查看用电量、超限时刻和小时读数](docs/demo/energy-explorer.png)

## 从高读数查到原始时刻

1. 在超限排行选择 **3 月 13 日 14 时**。这个 UTC 小时的读数为 12.6424 kWh，气温为 23.90 °C。点击其他日期可对照当天的小时分布。
2. 选择 **1 月 16 日**。当天有 21 条零用电读数，08 时至 10 时三条记录缺失，图中以斜纹标明。缺失记录不参与统计。
3. 点击 **导出日报 CSV**，获得所选区间按 UTC 汇总的日期、用电量和样本数。报告中的小时阈值按整个查询区间计算，选择某一天不会改动阈值。

## 查询优化

**日趋势查询实测**　原始 2,180 条公开读数上，全表读取后用 Python 汇总的中位耗时为 7.02 ms，由 PostgreSQL 汇总为 1.20 ms。把相同读数扩容到 100 个建筑 ID 后，两种查询分别为 849.95 ms 和 2.88 ms，结果均为 92 个相同的 UTC 日汇总点。

[PostgreSQL 查询](app/repository.py) · [三个分析工具](app/tools.py) · [诊断服务](app/diagnosis.py) · [持续集成](https://github.com/chensz-u/building-energy-ai-mvp/actions/workflows/ci.yml)

## 季度数据核对

**2016 年第一季度，`Panther_education_Misty` 有多少个小时的电表读数偏高？**

2,184 个小时中，4 个时点缺少气温。保留能与气温匹配的 2,180 条电表读数后，按均值加 1.5 倍总体标准差计算阈值，增量下限为 1 kWh，得到约 1.99 kWh。**75 条读数超过阈值**，值得回看相应时段的用电情况。样本没有设备故障标签，无法据此判断故障数量。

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

需要修改日期范围时，启动只读样本服务 `python -m uvicorn app.demo:app --host 127.0.0.1 --port 8081`，打开[分析页](http://127.0.0.1:8081/)。离线 HTML 只展示导出时的完整季度，可以筛选日期查看小时明细。用 `python scripts/export_dashboard.py --output docs/demo/Building-Energy.html` 重新导出，脚本只读取仓库内公开样本。

## 数据库查询与一致性

- [FastAPI](app/main.py) 每个进程维护 1 到 8 个数据库连接。一次综合诊断在同一只读、可重复读事务中查询趋势、异常和气温相关性。中途导入的新读数从下一次诊断开始可见。
- 按建筑和时间范围筛选后，PostgreSQL 分别计算 UTC 日总量、总体标准差与超限明细、Pearson 相关系数。异常判断使用未舍入的阈值，日总量和区间总量独立求和后再保留两位小数。
- [数据库集成测试](tests/test_postgres.py)比较 PostgreSQL 和 CSV 的完整响应，覆盖跨日边界、零方差、缺少样本、并发写入和旧库升级。CI 使用 PostgreSQL 16。本地运行这些测试时将 `ENERGY_TEST_DATABASE_URL` 指向允许创建临时测试模式的专用数据库，再执行 `python -m pytest -q`。未设置该变量时会跳过数据库测试。

## 使用 PostgreSQL 和 HTTP 接口

```sh
docker compose up -d --build
docker compose exec app python scripts/seed_data.py
curl http://localhost:8081/health
```

打开[分析页](http://localhost:8081/)查询库中的建筑和时间范围。数据库不可用时会显示错误。仅需小时明细时，可以在 [API 文档](http://localhost:8081/docs) 中调用 `GET /v1/readings/day`，传入 `building_id` 和 UTC 日期 `day`。例如[查看 1 月 16 日的 21 条记录](http://localhost:8081/v1/readings/day?building_id=Panther_education_Misty&day=2016-01-16)。

问答和诊断接口接受以下 JSON。

**单项查询**　`POST /v1/ask`

```json
{"building_id":"Panther_education_Misty","question":"定位该建筑的能耗异常"}
```

可选的 `start_time` 和 `end_time` 用于限定读数范围。例如查询跨越 UTC 午夜的三个小时。

```json
{"building_id":"Panther_education_Misty","question":"用电趋势","start_time":"2016-01-17T23:00:00Z","end_time":"2016-01-18T01:00:00Z"}
```

两个接口都包含起止时刻，未提供时区的时间按 UTC 解析。日期格式错误或起点晚于终点时返回 HTTP 422。检查回复中的工具名、参数、阈值和时间范围。还可以尝试“查看该建筑的能耗趋势”或“帮我推荐一部电影”，比较正常查询与超出范围的问题。

**综合诊断**　`POST /v1/diagnosis/report`

```json
{
  "buildingId": "Panther_education_Misty",
  "startTime": "2016-01-01T05:00:00Z",
  "endTime": "2016-04-01T03:00:00Z",
  "focus": "综合诊断"
}
```

同一份报告包含三个工具的调用记录、分项依据和报告编号。摘要只使用这次查询的计算结果。仅有一条记录或用电量、气温缺少变化时，诊断返回 `INSUFFICIENT_DATA`，保留已算出的用电趋势和超限读数，相关系数留空。已知建筑在所选时段没有记录时也返回 `INSUFFICIENT_DATA`。找不到建筑才返回 `BUILDING_NOT_FOUND`。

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

**已有数据库的升级**　[导入脚本](scripts/seed_data.py)先创建缺少的表和索引，然后执行[迁移 SQL](sql/migration.sql)，移除旧版三个未使用的 HVAC 列，将能耗字段升级为四位小数，并清理旧演示建筑 `B-01`、`B-02` 和 `B-03` 的样例记录。这些操作会修改已有数据，请仅在本项目的演示数据库上执行。公开样本按时间和建筑 ID 批量写入，重复导入时跳过内容相同的记录。

## 数据与适用范围

数据来自 Miller 等人的 [Building Data Genome Project 2 v1.0](https://doi.org/10.5281/zenodo.3887306)，按 CC BY 4.0 使用。本项目选择 Panther 站点的一栋建筑，将电表与气温按时点联结，并把 `America/New_York` 时间转换为 UTC。可通过[来源清单](data/bdg2_subset_manifest.json)、[处理脚本](scripts/prepare_bdg2_subset.py)和[缺失值报告](data/bdg2_panther_education_misty_2016_q1_report.json)核对处理过程。

这是个人复现的分析后端。问答由确定性规则选择工具，无需大模型。气温相关性只描述该建筑在选定时段的统计关系，不能直接推断原因、预测节能收益或控制设备。

[数据字典](docs/data_dictionary.md) · [演示步骤](docs/interview_demo.md) · [第三方资料与许可](THIRD_PARTY_NOTICES.md)
