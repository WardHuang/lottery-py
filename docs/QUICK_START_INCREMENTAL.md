# 增量/全量爬取 - 5分钟快速开始

## 🚀 一句话说明

**支持两种模式爬取开奖数据**：增量模式（仅爬取新数据，高效），全量模式（爬取指定数量，完整）。

---

## 📍 最简单的用法

### 增量爬取（推荐用于定时任务）

```bash
# 仅爬取新数据
curl -X POST "http://localhost:8000/crawl/draws/dlt"
```

**预期结果**：
```json
{
  "ok": true,
  "count": 2,      // 新增2期
  "skipped": 28,   // 跳过已有的28期
  "mode": "incremental"
}
```

### 全量爬取（推荐用于初始导入）

```bash
# 导入最新100期
curl -X POST "http://localhost:8000/crawl/draws/dlt?mode=full&limit=100"
```

**预期结果**：
```json
{
  "ok": true,
  "count": 100,
  "skipped": 0,
  "mode": "full"
}
```

---

## 🎯 应用场景速查表

| 场景         | 命令                            | 说明                         |
| ------------ | ------------------------------- | ---------------------------- |
| **定时更新** | `...?mode=incremental&limit=30` | 每天跑一次，仅保存新数据     |
| **初始导入** | `...?mode=full&limit=200`       | 首次使用，导入历史数据       |
| **修复错误** | `...?mode=full&limit=50`        | 重新爬取最新50期，覆盖旧数据 |
| **双色球**   | `...ssq?mode=incremental`       | 改成 `ssq` 即可              |

---

## 📊 两种模式对比

```
┌─────────────────────────────────────────────────────────────┐
│ 增量模式 (incremental) - 推荐用于定时任务                   │
├─────────────────────────────────────────────────────────────┤
│ ✓ 数据库操作少（90% 减少）                                  │
│ ✓ 幂等性：重复执行不会有问题                                │
│ ✓ 速度快：2-3秒完成                                        │
│ ✓ 适合每小时或每天执行                                      │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ 全量模式 (full) - 推荐用于初始化和修复                       │
├─────────────────────────────────────────────────────────────┤
│ ✓ 获取完整数据                                              │
│ ✓ 可覆盖更新已有数据                                        │
│ ✓ 用于数据修复和备份                                        │
│ ✓ 适合初始导入和周期性完整更新                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔧 实际操作步骤

### 1. 启动服务

```bash
# 在项目根目录运行
python -m app.main

# 输出类似这样表示成功
# INFO:     Uvicorn running on http://127.0.0.1:8000
```

### 2. 测试爬取

```bash
# 打开新终端，执行爬取
curl -X POST "http://localhost:8000/crawl/draws/dlt?mode=incremental&limit=30"

# 查看日志输出
# [爬虫] 开始爬取 dlt (incremental模式，最多30期)...
# [爬虫] incremental模式完成：新增3条，跳过27条，错误0条
```

### 3. 验证数据

```bash
# 查询数据库（使用 psql）
psql -h 39.105.221.46 -U postgres -d lottery_db

# 查看大乐透数据
lottery_db=# SELECT COUNT(*) FROM draw_result WHERE game_code='dlt';
 count
-------
   100
(1 row)

# 查看最新的几期
lottery_db=# SELECT issue, draw_date, front, back FROM draw_result 
            WHERE game_code='dlt' ORDER BY issue DESC LIMIT 5;
```

---

## 🐍 Python 代码示例

### 一次性爬取

```python
import requests

# 增量爬取
response = requests.post(
    "http://localhost:8000/crawl/draws/dlt",
    params={"mode": "incremental", "limit": 30}
)
result = response.json()
print(f"新增 {result['count']} 期，跳过 {result['skipped']} 期")
```

### 定时爬取

```python
from apscheduler.schedulers.background import BackgroundScheduler
import requests

scheduler = BackgroundScheduler()

# 每天凌晨2点自动爬取
scheduler.add_job(
    func=lambda: requests.post(
        "http://localhost:8000/crawl/draws/dlt",
        params={"mode": "incremental"}
    ),
    trigger="cron",
    hour=2,
    minute=0
)

scheduler.start()
```

---

## 🎨 Node.js / JavaScript 示例

```javascript
// 使用 fetch
const response = await fetch(
  'http://localhost:8000/crawl/draws/dlt?mode=incremental&limit=30',
  { method: 'POST' }
);

const result = await response.json();
console.log(`新增 ${result.count} 期，跳过 ${result.skipped} 期`);
```

---

## 📋 快速检查清单

在使用前确保：

- [ ] 服务已启动（`http://localhost:8000/health` 返回 200）
- [ ] 数据库已初始化（表存在）
- [ ] `sys_param` 表有爬虫配置

```bash
# 检查数据库连接
psql postgresql://postgres:Root!!2022@39.105.221.46:5432/lottery_db -c "SELECT 1"

# 检查 sys_param 表
psql postgresql://postgres:Root!!2022@39.105.221.46:5432/lottery_db \
  -c "SELECT COUNT(*) FROM sys_param"
```

---

## 🔍 常见问题排查

### Q: 返回 count=0 但 skipped=30

**答**：正常！说明数据库中已有这30期数据。

```json
{
  "ok": true,
  "count": 0,      // 没有新数据
  "skipped": 30,   // 所有都是已有的
  "mode": "incremental"
}
```

### Q: 返回错误：无法连接到数据库

**答**：
1. 检查网络连接
2. 检查 `.env` 中的数据库配置
3. 检查数据库是否在线

### Q: 返回错误：配置参数读取失败

**答**：数据库中缺少配置参数，需要执行初始化脚本。

```bash
psql postgresql://postgres:Root!!2022@39.105.221.46:5432/lottery_db -f sql/001_init.sql
```

---

## 🧪 完整测试脚本

```bash
# 运行自动化测试（包括所有场景）
python test_incremental_fetch.py

# 输出示例
# ✓ 首次增量爬取成功，新增 3 期数据
# ✓ 第二次增量爬取成功
# ✓ 全量爬取成功，保存 100 期数据
# ✓ 双色球增量爬取成功
# ...
# 总体: 7/7 测试通过
```

---

## 📚 更多文档

- **详细使用**：[INCREMENTAL_FETCH.md](INCREMENTAL_FETCH.md)
- **完整功能说明**：[FEATURE_COMPLETION.md](FEATURE_COMPLETION.md)
- **API 文档**：[API_DOCUMENTATION.md](API_DOCUMENTATION.md)

---

## 💡 最佳实践

### 定时爬取配置

```python
# 推荐配置：每天凌晨2点增量爬取
mode = "incremental"
limit = 30
schedule = "cron(0 2 * * ?)"  # 每天凌晨2点
```

### 初始导入配置

```python
# 推荐配置：一次性导入200期
mode = "full"
limit = 200
```

### 监控配置

```python
# 定期检查爬取健康状态
if result.get('warnings'):
    logger.warning(f"爬取警告: {result['warnings']}")

if not result['ok']:
    send_alert(f"爬取失败: {result['error']}")
```

---

**准备好了吗？试试最简单的命令：**

```bash
curl -X POST "http://localhost:8000/crawl/draws/dlt"
```

就这么简单！ 🎉
