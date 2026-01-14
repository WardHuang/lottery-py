# 增量/全量爬取功能文档

## 概述

新增了对开奖结果爬取的灵活控制，支持两种爬取模式：
- **增量爬取** (`incremental`)：仅爬取新数据，避免重复存储
- **全量爬取** (`full`)：爬取指定数量的最新数据，无视已存储数据

## API 端点

### POST `/crawl/draws/{game_code}`

爬取指定游戏的开奖结果。

#### 请求参数

| 参数        | 类型           | 默认值        | 说明                                        |
| ----------- | -------------- | ------------- | ------------------------------------------- |
| `game_code` | String (路径)  | 必填          | 游戏代码：`dlt`（大乐透）或 `ssq`（双色球） |
| `mode`      | String (查询)  | `incremental` | 爬取模式：`incremental` 或 `full`           |
| `limit`     | Integer (查询) | `30`          | 爬取数量限制（最多期数）                    |

#### 响应格式

```json
{
  "ok": true,
  "count": 10,
  "skipped": 5,
  "mode": "incremental",
  "warnings": ["处理数据失败: xxx", "..."]  // 可选，仅在有错误时返回
}
```

或（失败时）：

```json
{
  "ok": false,
  "error": "错误描述信息",
  "mode": "incremental"
}
```

#### 响应字段说明

| 字段       | 类型    | 说明                                 |
| ---------- | ------- | ------------------------------------ |
| `ok`       | Boolean | 是否成功                             |
| `count`    | Integer | 新增的数据条数                       |
| `skipped`  | Integer | 跳过的条数（增量模式中已存在的期号） |
| `mode`     | String  | 使用的爬取模式                       |
| `error`    | String  | 错误信息（失败时）                   |
| `warnings` | Array   | 处理过程中的警告信息（最多5条）      |

## 使用场景

### 场景1：首次爬取数据

使用全量模式快速获取最新的开奖数据：

```bash
curl -X POST "http://localhost:8000/crawl/draws/dlt?mode=full&limit=100"
```

**说明**：
- 爬取大乐透最新100期数据
- 忽略已存储的数据，无论数据库中是否存在

### 场景2：定期更新数据

使用增量模式仅爬取新数据，提高效率：

```bash
curl -X POST "http://localhost:8000/crawl/draws/dlt?mode=incremental&limit=30"
```

**说明**：
- 检查数据库中最后一期数据
- 仅爬取新发布的期号
- 如果数据库为空，则爬取最新30期
- 避免重复爬取已存储的数据

### 场景3：定时任务调度

在 APScheduler 中使用增量模式定时更新：

```python
# 每天凌晨2点自动爬取新数据
scheduler.add_job(
    func=requests.post,
    args=["http://localhost:8000/crawl/draws/dlt?mode=incremental"],
    trigger="cron",
    hour=2,
    minute=0
)
```

## 爬取模式详解

### incremental（增量）模式

**工作流程**：

```
1. 查询数据库获取最后一期数据 → get_latest_draw(db, game_code)
   ├─ 如果存在：记录最后一期的期号
   └─ 如果不存在：爬取最多 limit 期

2. 从API爬取最新数据 → fetch_sporttery_history() / fetch_cwl_history()

3. 处理每条数据：
   ├─ 检查该期号是否在数据库中
   ├─ 存在：跳过（计入 skipped）
   └─ 不存在：保存到数据库（计入 count）

4. 返回：{ok: true, count: N, skipped: M, mode: "incremental"}
```

**优势**：
- ✅ 高效：仅保存新数据，减少不必要的数据库操作
- ✅ 幂等性：重复调用不会重复存储数据
- ✅ 适合定时任务：可以频繁调用而无性能影响

**示例输出**：

```json
{
  "ok": true,
  "count": 3,
  "skipped": 2,
  "mode": "incremental"
}
```

说明：
- 新增3期数据
- 跳过2期（已存在的数据）
- 总共爬取了5期数据

### full（全量）模式

**工作流程**：

```
1. 从API爬取指定数量的最新数据 → fetch_sporttery_history(limit)

2. 处理每条数据：
   ├─ 验证数据有效性
   ├─ 无视数据库中是否存在该期号
   └─ 保存/覆盖到数据库（update_or_insert）

3. 返回：{ok: true, count: N, skipped: 0, mode: "full"}
```

**优势**：
- ✅ 完整：保证拥有指定期数的数据
- ✅ 覆盖更新：可以修正之前保存的错误数据
- ✅ 灵活：可用于数据迁移、备份、修复

**示例输出**：

```json
{
  "ok": true,
  "count": 100,
  "skipped": 0,
  "mode": "full"
}
```

说明：
- 爬取了100期数据
- 全部都被保存到数据库（覆盖已有数据）

## 错误处理

### HTTP 错误

#### 567 Unknown Status（未知服务器错误）

**现象**：sporttery API 返回567状态码

**处理方式**：
- 自动重试机制：最多重试3次，指数退避延迟（1s → 2s → 4s）
- 如果仍然失败，返回错误响应

**排查步骤**：
1. 检查目标API服务是否在线
2. 检查网络连接
3. 检查是否被IP限制（使用代理或更换IP）
4. 查看爬虫日志获取详细错误信息

#### 429 Too Many Requests（请求过频繁）

**现象**：超出API限制

**处理方式**：
- 自动重试，使用指数退避延迟
- 建议在定时任务中增加间隔时间

**改善建议**：
- 减少调用频率
- 增加 `limit` 参数的值，减少调用次数

### 数据错误

#### 跳过无效数据

某些爬取的数据可能不符合预期格式，会自动跳过：

```python
if not issue or len(front) == 0:
    logger.debug(f"[爬虫] 跳过无效数据: {it}")
    skipped += 1
    continue
```

这类情况会在响应中的 `skipped` 字段反映。

## 配置参数

爬取行为受以下 `sys_param` 表配置影响：

### 大乐透配置

```sql
-- 数据源端点
SELECT * FROM sys_param 
WHERE key = 'source' AND name = 'sporttery' AND param = 'endpoint';
-- 期号映射
SELECT * FROM sys_param 
WHERE key = 'game' AND name = 'dlt' AND param = 'sporttery_mapping';
```

### 双色球配置

```sql
-- 数据源端点
SELECT * FROM sys_param 
WHERE key = 'source' AND name = 'cwl' AND param = 'endpoint';
-- 游戏配置
SELECT * FROM sys_param 
WHERE key = 'game' AND name = 'ssq' AND param = 'cwl_mapping';
```

## 程序集成示例

### Python 使用 requests

```python
import requests
import json

# 增量爬取
response = requests.post(
    "http://localhost:8000/crawl/draws/dlt",
    params={
        "mode": "incremental",
        "limit": 30
    }
)

result = response.json()
print(f"新增数据: {result['count']}")
print(f"跳过数据: {result['skipped']}")
```

### JavaScript 使用 fetch

```javascript
// 全量爬取
const response = await fetch(
  'http://localhost:8000/crawl/draws/dlt?mode=full&limit=100',
  { method: 'POST' }
);

const result = await response.json();
console.log(`新增数据: ${result.count}`);
if (result.warnings) {
  console.warn(`警告: ${result.warnings.join('; ')}`);
}
```

### cURL 命令

```bash
# 增量爬取（默认）
curl -X POST "http://localhost:8000/crawl/draws/dlt"

# 全量爬取，最新100期
curl -X POST "http://localhost:8000/crawl/draws/dlt?mode=full&limit=100"

# 增量爬取，最多30期
curl -X POST "http://localhost:8000/crawl/draws/dlt?mode=incremental&limit=30"

# 双色球全量爬取
curl -X POST "http://localhost:8000/crawl/draws/ssq?mode=full&limit=50"
```

## 性能考虑

### incremental 模式性能

| 操作                | 成本   | 备注              |
| ------------------- | ------ | ----------------- |
| `get_latest_draw()` | 低     | 单行查询，有索引  |
| API爬取             | 中     | 依赖网络和API响应 |
| 存储新数据          | 低     | 仅存储新期号      |
| **总计**            | **中** | 推荐用于定时更新  |

### full 模式性能

| 操作     | 成本      | 备注                     |
| -------- | --------- | ------------------------ |
| API爬取  | 中        | 同上                     |
| 覆盖存储 | 中        | 可能涉及大量UPDATE       |
| **总计** | **中-高** | 推荐仅用于初始导入或修复 |

### 优化建议

1. **选择合适的 limit**：
   - 初始导入：`limit=100+`
   - 定时更新：`limit=30`（每期间隔约2-3天）

2. **调度间隔**：
   ```
   - 高频交易场景：每2-4小时更新一次（增量）
   - 标准场景：每天1-2次（增量）
   - 备份场景：每周全量更新一次（full）
   ```

3. **并发控制**：
   - 避免并发调用相同游戏代码的爬虫
   - 不同游戏代码可以并发调用

## 故障排查

### 问题1：增量模式一直返回 count=0

**原因**：
- 所有期号都已存在于数据库中
- 没有新的开奖数据发布

**解决方案**：
- 查看 `skipped` 字段确认是否跳过了数据
- 如果 `skipped > 0`，说明工作正常
- 等待新开奖数据发布

### 问题2：full 模式数据丢失

**原因**：
- 网络中断导致爬取不完整
- API 服务异常

**解决方案**：
- 查看返回的 `warnings` 字段获取详细错误
- 检查爬虫日志：`tail -f logs/lottery_ai.log | grep "爬虫"`
- 重新调用API接口

### 问题3：爬虫速度缓慢

**原因**：
- 网络延迟
- 重试次数过多（API 频繁返回错误）
- 数据库性能低下

**解决方案**：
- 检查网络连接质量
- 查看爬虫日志中的重试信息
- 如果频繁触发重试，可能是被API限制，需要降低频率

## 相关源代码

- **爬虫逻辑**：[collector/draws/sporttery.py](../collector/draws/sporttery.py)
- **服务层**：[app/services.py](../app/services.py#L30)
- **API端点**：[app/api.py](../app/api.py#L16)
- **数据访问**：[infra/repos.py](../infra/repos.py)

## 更新日志

### v1.1.0 (Latest)

- ✅ 新增 `incremental` 和 `full` 爬取模式
- ✅ 新增 `limit` 参数控制爬取数量
- ✅ 改进错误处理和日志记录
- ✅ 支持 dlt 和 ssq 两种游戏
- ✅ 完整的幂等性保证（增量模式）
