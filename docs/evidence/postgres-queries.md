# PostgreSQL 查询优化实测

同一个问题贯穿三组查询。给定建筑 `Panther_education_Misty`，按 UTC 日期汇总第一季度的 2,180 条读数，返回每日用电量、样本数、总量和时间范围。三组查询都返回 92 个相同的日汇总点，脚本逐次比较完整结果。

| 查询方式 | 原始样本中位数 | 扩容样本中位数 | 扩容时数据库返回行数 |
| --- | ---: | ---: | ---: |
| 全表按时间排序，Python 筛选和汇总 | 7.018 ms | 849.954 ms | 218,000 |
| PostgreSQL 按建筑筛选，Python 汇总 | 7.046 ms | 18.227 ms | 2,180 |
| PostgreSQL 按建筑筛选并按日汇总 | 1.195 ms | 2.876 ms | 92 |

[原始样本的五轮耗时和执行计划](postgres-1.json) · [扩容样本的五轮耗时和执行计划](postgres-100.json) · [基准脚本](../../scripts/benchmark_queries.py)

## 怎么读执行计划

[旧查询](https://github.com/chensz-u/building-energy-ai-mvp/blob/990ffd1866bda80947b49924ddc8a6f7cef96417/app/repository.py)按时间读取整张表，Python 才知道用户想查哪栋楼。扩容后，数据库虽然通过主键索引按顺序读取，仍要把 218,000 条记录发送给应用。

[新版查询](../../app/repository.py)将建筑 ID 和时间上下界作为参数传入 SQL。时间列直接参与范围比较，只在按日分组时转换为 UTC。原有的 `(building_id, observed_at)` 索引可以同时处理等值筛选和时间范围。

- 单建筑样本中，查询整季度需要全部读数，优化器选择顺序扫描。增加建筑筛选条件的收益很小，主要收益来自数据库聚合。
- 扩容样本中，单楼整季度查询通过位图索引扫描定位 2,180 条读数。按日汇总后返回 92 行，异常查询返回 75 个超限时点，天气相关性查询返回 1 行统计值。
- 取 UTC 1 月 17 日 23 时至 18 日 1 时，执行计划里的 `Index Cond` 同时包含建筑 ID、开始和结束时间。索引扫描读出 3 行，按 UTC 跨日汇总为 2 行。执行计划中的时区偏移来自数据库会话。

## 复现条件

本机环境为 Windows、PostgreSQL 16.16、Python 3.11.15 和 psycopg 3.2.4。原始样本为 [BDG2 单栋建筑公开子集](../../data/bdg2_subset_manifest.json)。扩容样本保留原建筑，再用 99 个新 ID 复制相同读数，用来测量多建筑表中的筛选成本。它只有一种真实的用电曲线。

每次运行使用一个数据库连接和一张会话临时表，按项目表结构建表、导入样本并执行 `ANALYZE`。先预热一次，再交替改变三种查询的顺序，各计时五次。两组 Python 对照共用当前离线算法，第一组复用旧版 SQL。计时包含查询、读取结果和生成趋势字典，排除建库、建连、HTTP、JSON 序列化和单独采集执行计划的时间。结果仅描述这次单连接实验，生产延迟还取决于并发、数据分布和磁盘缓存。

在仓库根目录启动 Compose 后运行以下命令。也可以给本地脚本设置 `DATABASE_URL` 连接 PostgreSQL 16，数据库角色需要创建临时表的权限。

```sh
docker compose exec -T app python scripts/benchmark_queries.py --buildings 1
docker compose exec -T app python scripts/benchmark_queries.py --buildings 100
```

脚本在同一连接上执行 `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON)`，保留主要节点、索引条件、返回行数和本地缓冲块访问次数。CI 会归档每次运行的扩容结果，检查结果一致性。耗时和计划节点随环境变化，不设固定速度门槛。
