# 能源 MVP 容器评测终端证据

执行时间：2026-07-30。Docker Compose 启动 PostgreSQL 后执行样例入库和评测；输出写入临时目录，随后删除，没有提交数据库文件。

```bash
docker compose up -d --build
docker compose exec -T app python scripts/seed_data.py
docker compose exec -T app python scripts/run_evaluation.py
docker compose down
```

从实际输出提取的安全摘要：

```json
{
  "standard": 20,
  "standard_failures": 0,
  "boundary": 3,
  "boundary_failures": 0,
  "boundary_statuses": [
    {"id": "bq01", "actual_status": "UNSUPPORTED_QUESTION", "passed": true},
    {"id": "bq02", "actual_status": "BUILDING_NOT_FOUND", "passed": true},
    {"id": "bq03", "actual_status": "INSUFFICIENT_DATA", "passed": true}
  ]
}
```

该结果只验证工具路由、证据返回和边界处理，不代表真实园区数据效果、节能效果或生产性能。
