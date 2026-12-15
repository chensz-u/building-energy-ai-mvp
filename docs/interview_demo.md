# Building Energy AI MVP 面试演示

时长目标：3 分钟。它是个人复现 MVP，使用 Building Data Genome Project 2 v1.0 的单建筑 2016 Q1 公开子集，不接入原比赛数据或外部模型。

## 无需启动服务的演示

下载并打开[单文件报告](demo/Building-Energy.html)。选择超限排行第一项核对用电量和同时刻气温，再切换至 1 月 16 日，对照零读数与斜纹标出的三个缺失时刻。点击“导出日报 CSV”，核对 92 个日汇总点、2,180 条读数。需要演示重新选择日期范围和数据库筛选时，使用下面的服务模式。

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

## 3. 展示查询计划（约 1 分钟）

打开[三组查询的对照实验](evidence/postgres-queries.md)。先解释旧查询为什么即使用了主键索引也很慢，再对照按楼筛选、数据库聚合两步各减少了多少传输。扩容实验用同一栋楼的读数复制出 100 个建筑 ID，三种方案最终都返回相同的 92 个日汇总点。

可以继续演示[并发导入测试](../tests/test_postgres.py)。一个连接生成报告，另一个连接插入读数，本次报告的各项统计仍使用同一批样本，下一次报告才会读到新数据。

项目用公开数据复现历史分析。75 个统计超限点可供复核，样本没有设备故障标签，无法评估故障诊断准确率。

可复现输出见 [`evidence/evaluation-v2.md`](evidence/evaluation-v2.md) 和 [`evidence/tool-trace-and-export-v1.md`](evidence/tool-trace-and-export-v1.md)。
