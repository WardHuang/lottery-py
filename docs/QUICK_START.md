# Lottery AI - 快速开始指南

## 5分钟快速启动

### 前置条件
- Docker & Docker Compose
- Python 3.9+
- Git

### 1. 克隆和配置（1分钟）

```bash
# 进入项目目录
cd lottery_ai

# 创建环境文件
cp .env.example .env

# 或手动创建 .env
cat > .env << EOF
DATABASE_URL=postgresql+psycopg://lottery:lottery@127.0.0.1:5432/lottery_ai
APP_TIMEZONE=Asia/Shanghai
ENABLE_SCHEDULER=0
SCHED_CRAWL_MINUTES=120
SCHED_ANALYZE_MINUTES=180
MODEL_DIR=./models
DEFAULT_GAME_CODE=dlt
EOF
```

### 2. 启动数据库（2分钟）

```bash
# 启动PostgreSQL容器
docker compose up -d

# 验证数据库启动
docker compose ps
# 应该看到 postgres 容器处于 Up 状态

# 验证数据库连接
docker compose exec postgres psql -U lottery -d lottery_ai -c "SELECT COUNT(*) FROM draw_result;"
# 应该返回 0
```

### 3. 安装依赖（1分钟）

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 4. 启动API服务（1分钟）

```bash
# 启动FastAPI服务
uvicorn app.api:app --reload --port 8000

# 应该看到:
# INFO:     Uvicorn running on http://127.0.0.1:8000
# INFO:     Application startup complete
```

### 5. 验证服务（立即）

```bash
# 在新终端中
curl http://127.0.0.1:8000/health

# 应该返回:
# {"ok":true}
```

✅ **完成！** 服务已启动并可用

---

## 完整工作流示例

### 场景：预测下一期彩票

```bash
# ===== 步骤1：爬取开奖结果 =====
curl -X POST http://127.0.0.1:8000/crawl/draws/dlt
# 响应示例:
# {
#   "ok": true,
#   "count": 1,
#   "issues": [{"issue": "2026006", "front_nums": [...], "back_nums": [...]}]
# }

# ===== 步骤2：爬取作者预测 =====
curl -X POST http://127.0.0.1:8000/crawl/authors/dlt
# 响应示例:
# {
#   "ok": true,
#   "count": 8,
#   "predictions": [...]
# }

# ===== 步骤3：分析已开奖期号（可选，用于优化模型） =====
curl -X POST http://127.0.0.1:8000/analyze/dlt/2026006
# 更新规则权重，这样下次预测会更准

# ===== 步骤4：预测下一期 =====
curl -X POST http://127.0.0.1:8000/predict/dlt/2026007
# 响应包含:
# - tiers: 4档位预测（15/6, 10/4, 7/2, 5/2）
# - recommendation: Bandit推荐的最优档位
# - tickets: 具体注单
# - evidence: 每个号码的规则证据

# ===== 步骤5：查询预测结果 =====
curl http://127.0.0.1:8000/ai/dlt/2026007
# 获取详细的AI预测信息
```

---

## 常用命令速查表

### 数据库相关

```bash
# 查看数据库状态
docker compose ps

# 进入数据库交互界面
docker compose exec postgres psql -U lottery -d lottery_ai

# 备份数据库
docker compose exec postgres pg_dump -U lottery -d lottery_ai > backup.sql

# 恢复数据库
docker compose exec -T postgres psql -U lottery -d lottery_ai < backup.sql

# 清空所有数据
docker compose exec postgres psql -U lottery -d lottery_ai -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"

# 停止数据库
docker compose down

# 重建数据库（清除所有数据）
docker compose down -v
docker compose up -d
```

### API相关

```bash
# 启动服务（开发模式）
uvicorn app.api:app --reload --port 8000

# 启动服务（生产模式）
uvicorn app.api:app --host 0.0.0.0 --port 8000 --workers 4

# 查看API文档
# 在浏览器中访问: http://127.0.0.1:8000/docs

# 测试健康状态
curl http://127.0.0.1:8000/health
```

### Python相关

```bash
# 激活虚拟环境
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate      # Windows

# 安装新依赖
pip install <package_name>

# 更新依赖文件
pip freeze > requirements.txt

# 运行特定模块
python -m app.api

# 进入Python交互式环境
python
```

### 日志相关

```bash
# 查看数据库日志
docker compose logs postgres

# 实时查看日志
docker compose logs -f

# 查看特定服务日志
docker compose logs postgres -n 100

# 清除日志
docker compose logs --no-color > docker-compose.log
```

---

## Docker Compose 常用操作

```bash
# 启动所有服务
docker compose up -d

# 停止所有服务
docker compose down

# 重启所有服务
docker compose restart

# 查看服务状态
docker compose ps

# 查看日志
docker compose logs -f

# 执行命令
docker compose exec postgres <command>

# 构建镜像
docker compose build

# 删除卷（数据）
docker compose down -v

# 查看资源使用
docker compose stats
```

---

## 故障排查快速表

| 问题           | 现象                       | 解决方案                                   |
| -------------- | -------------------------- | ------------------------------------------ |
| 数据库连接失败 | `psycopg.OperationalError` | `docker compose logs postgres` 检查日志    |
| 端口被占用     | `Address already in use`   | `netstat -an \| grep 8000` 查找进程        |
| 模块导入错误   | `ModuleNotFoundError`      | `pip install -r requirements.txt` 重装依赖 |
| 网络超时       | 爬虫无响应                 | 检查网络，手动访问网站                     |
| 数据库大小     | 磁盘空间不足               | 清理旧数据或扩展磁盘                       |

---

## 下一步

### 推荐阅读文档

1. **[项目介绍](PROJECT_OVERVIEW.md)** - 了解整体架构和业务流程
2. **[API文档](API_DOCUMENTATION.md)** - 详细的接口调用说明
3. **[数据库配置](DATABASE_AND_CONFIG.md)** - 数据模型和配置说明

### 推荐操作

1. ✅ 启动服务并验证可用
2. ✅ 查看API文档：`http://127.0.0.1:8000/docs`
3. ✅ 爬取测试数据
4. ✅ 执行第一次预测
5. ✅ 查看预测结果

### 进阶功能

- 🔧 自定义规则配置
- 📊 模型性能调优
- 🤖 策略优化（Bandit）
- 📈 数据分析和可视化
- 🚀 生产环境部署

---

## 获取帮助

### 查看API文档
```
http://127.0.0.1:8000/docs         # Swagger UI
http://127.0.0.1:8000/redoc        # ReDoc
```

### 查看项目代码结构
```bash
tree -I '__pycache__|*.pyc' -L 2
```

### 检查依赖版本
```bash
pip list | grep -E 'fastapi|sqlalchemy|lightgbm|pandas'
```

### 查看数据库表
```bash
docker compose exec postgres psql -U lottery -d lottery_ai -c "\dt"
```

---

## 常见问题解答

**Q: 如何修改时区？**
```bash
# 编辑 .env
APP_TIMEZONE=Asia/Shanghai
# 或改为其他时区，如 America/New_York
```

**Q: 如何禁用爬虫？**
```python
# app/scheduler.py 中注释相关任务
# 或在 .env 中设置
ENABLE_SCHEDULER=0
```

**Q: 如何添加新的爬虫源？**
```
1. 在 collector/authors/ 添加新的爬虫类
2. 在 app/services.py 中注册
3. 重启服务
```

**Q: 模型多久训练一次？**
```
- 自动：预测时如果模型不存在，会自动训练
- 手动：调用 /train API（如果实现）
- 定时：启用 ENABLE_SCHEDULER=1 后定期训练
```

**Q: 如何导出预测结果？**
```bash
# 查询API获取JSON数据
curl http://127.0.0.1:8000/ai/dlt/2026007 | jq > result.json

# 或直接从数据库导出
docker compose exec postgres psql -U lottery -d lottery_ai \
  -c "COPY ai_prediction TO STDOUT WITH CSV HEADER" > predictions.csv
```

---

## 性能优化建议

- 📊 使用索引加速查询（已默认配置）
- 🔄 启用连接池（已默认配置）
- 💾 定期清理旧数据（建议保留1年）
- 📈 使用分页查询大数据集
- 🔌 启用数据库缓存

---

## 生产环境部署

### 推荐配置

```bash
# .env.prod
DATABASE_URL=postgresql+psycopg://user:secure_password@db.example.com:5432/lottery_ai
APP_TIMEZONE=Asia/Shanghai
ENABLE_SCHEDULER=1
SCHED_CRAWL_MINUTES=60
SCHED_ANALYZE_MINUTES=120
MODEL_DIR=/var/lottery_ai/models
DEFAULT_GAME_CODE=dlt
```

### Docker生产镜像

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 启动生产环境

```bash
docker build -t lottery_ai:latest .

docker run -d \
  --name lottery_ai \
  -p 8000:8000 \
  --env-file .env.prod \
  --volume /var/lottery_ai/models:/app/models \
  lottery_ai:latest
```

---

## 支持和反馈

- 📧 项目问题：提交 Issue
- 💡 改进建议：讨论功能需求
- 🐛 Bug报告：详细描述复现步骤

---

**最后更新**: 2026-01-14  
**版本**: 1.0.0

