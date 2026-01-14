# 多页爬取功能修复 - 技术说明

## 问题分析

用户遇到的问题：
```
期望爬取: 300期 (mode=full&limit=300)
实际爬取: 100条数据
```

### 根本原因

原始的 `fetch_sporttery_history()` 函数没有实现分页逻辑，虽然传递了 `term_limits` 参数给 API，但只进行了一次 API 请求。

体彩网 API 返回的单页数据受 `pageSize` 限制（通常为 30 条），一次请求最多返回约 100 条左右的数据。

## 解决方案

### 修改点 1：`collector/draws/sporttery.py` - 实现多页爬取

**关键变更**：
1. **分页循环** - 增加 while 循环，循环爬取多页数据直至达到目标期数
2. **进度跟踪** - 维护 `collected` 变量跟踪已获取的数据量
3. **智能终止** - 当 API 返回空数据时自动停止分页
4. **错误恢复** - 某页失败时不影响已获取的数据

**新增日志**：
```
[Sporttery] 开始多页爬取，目标 300 期，每页 30 条
[Sporttery] 第 1 页获取 30 条数据
[Sporttery] 第 2 页获取 30 条数据
[Sporttery] 第 3 页获取 30 条数据
...
[Sporttery] 分页爬取完成，共获取 300 条数据
```

### 实现细节

```python
# 伪代码流程
collected = 0
target = 300
page = 1

while collected < target:
    # 爬取第 page 页
    items = fetch_page(page, pageSize=30)
    
    if not items:
        # API 返回空，停止分页
        break
    
    all_items.extend(items)
    collected += len(items)
    page += 1

return all_items  # 返回所有页的数据合并
```

## 预期效果

### 修改前

```
请求参数: mode=full&limit=300
API 调用: 1 次
返回数据: 100 条（API 一次性限制）
日志输出:
  [Sporttery] 成功获取 100 条数据
```

### 修改后

```
请求参数: mode=full&limit=300
API 调用: 10 次（300/30 = 10 页）
返回数据: 300 条（完整）
日志输出:
  [Sporttery] 开始多页爬取，目标 300 期，每页 30 条
  [Sporttery] 第 1 页获取 30 条数据
  [Sporttery] 第 2 页获取 30 条数据
  ...
  [Sporttery] 第 10 页获取 30 条数据
  [Sporttery] 分页爬取完成，共获取 300 条数据
```

## 日志示例

### 正常的多页爬取日志

```
2026-01-14 23:30:00 - app.services - INFO - [爬虫] 开始爬取 dlt (full模式，最多300期)...
2026-01-14 23:30:00 - collector.draws.sporttery - INFO - [Sporttery] 开始多页爬取，目标 300 期，每页 30 条
2026-01-14 23:30:01 - collector.draws.sporttery - INFO - [Sporttery] 第 1 页获取 30 条数据
2026-01-14 23:30:02 - collector.draws.sporttery - INFO - [Sporttery] 第 2 页获取 30 条数据
2026-01-14 23:30:03 - collector.draws.sporttery - INFO - [Sporttery] 第 3 页获取 30 条数据
...
2026-01-14 23:30:30 - collector.draws.sporttery - INFO - [Sporttery] 第 10 页获取 30 条数据
2026-01-14 23:30:31 - collector.draws.sporttery - INFO - [Sporttery] 分页爬取完成，共获取 300 条数据
2026-01-14 23:30:45 - app.services - INFO - [爬虫] full模式完成：新增300条，跳过0条，错误0条
```

## 性能影响

### 网络开销

| 场景              | API调用次数 | 数据量 | 耗时     |
| ----------------- | ----------- | ------ | -------- |
| limit=30（1页）   | 1           | 30     | ~1-2秒   |
| limit=100（4页）  | 4           | 100    | ~4-6秒   |
| limit=300（10页） | 10          | 300    | ~10-15秒 |

### 重试机制

每页独立重试（最多3次），确保网络波动时的稳定性：
- 第1页失败3次后立即返回已获取的数据
- 后续页失败3次后记录警告并停止

## 测试方法

### 快速测试

```bash
# 启动应用
python -m uvicorn app.api:app --host 127.0.0.1 --port 8000 --reload

# 新开终端，执行多页爬取
curl -X POST "http://localhost:8000/crawl/draws/dlt?mode=full&limit=300"

# 查看日志
tail -f logs/crawler.log
```

### 验证脚本

```bash
python test_multi_page.py
```

此脚本会测试：
- 爬取 300 期数据
- 爬取 60 期数据
- 验证返回的数据量是否符合预期

## 支持的模式

### 增量爬取 (incremental)

```
limit=30 → 最多爬取 30 期新数据
实际可能: 0-30 期（取决于新增数据）
API调用: 1 页（自动限制）
```

### 全量爬取 (full)

```
limit=100 → 爬取 100 期数据
实际: 100 期（完整）
API调用: 4 页（100/30 ≈ 4）

limit=300 → 爬取 300 期数据  
实际: 300 期（完整）
API调用: 10 页（300/30 = 10）

limit=500 → 爬取 500 期数据
实际: ~500 期（取决于 API 数据量）
API调用: 17 页（500/30 ≈ 17）
```

## 向后兼容性

✅ **完全兼容**

- 现有代码无需修改
- 增量爬取逻辑保持不变
- 只是扩展了全量爬取的数据获取能力

## 常见问题

### Q: 为什么 limit=300 却只有 290 条数据？

**A**: 可能原因：
1. API 数据库中没有 300 期完整数据（最新的数据少于 300 期）
2. 某个中间页没有返回预期的数据
3. 网络中断导致提前停止

查看日志可以判断：
```
[Sporttery] 分页爬取完成，共获取 290 条数据
```

### Q: 多页爬取会不会导致被 IP 封禁？

**A**: 低概率，原因：
1. 我们使用了 modern User-Agent 和完整的 HTTP 头
2. 两个请求间没有特殊延迟（正常的网页浏览不会有延迟）
3. 总爬取时间仍在秒级（正常用户浏览时间）
4. 体彩网 API 为公开接口，允许正常爬虫访问

### Q: 增量爬取会不会变成多页？

**A**: 不会。增量爬取默认 `limit = min(limit, page_size) = 30`，始终只爬取 1 页。

## 关联文档

- [INCREMENTAL_FETCH.md](../docs/INCREMENTAL_FETCH.md) - 完整的功能说明
- [QUICK_START_INCREMENTAL.md](../docs/QUICK_START_INCREMENTAL.md) - 快速开始指南
- [CHANGELOG_V1.1.0.md](../docs/CHANGELOG_V1.1.0.md) - 版本更新日志
