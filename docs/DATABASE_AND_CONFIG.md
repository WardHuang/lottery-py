# Lottery AI - 数据库和配置文档

## 目录
1. [数据库架构](#数据库架构)
2. [数据库初始化](#数据库初始化)
3. [环境配置](#环境配置)
4. [系统参数](#系统参数)
5. [性能优化](#性能优化)
6. [备份和恢复](#备份和恢复)

---

## 数据库架构

### 数据库信息
- **数据库系统**: PostgreSQL 12+
- **驱动程序**: psycopg (Python3 asyncio驱动)
- **ORM框架**: SQLAlchemy 2.0
- **字符编码**: UTF-8
- **时区**: UTC (应用层转换为 Asia/Shanghai)

### 表结构概览

```
┌─────────────────────────────────────────────┐
│           Core Tables (核心表)              │
├─────────────────────────────────────────────┤
│ • draw_result              开奖结果表        │
│ • author_prediction        作者预测表        │
│ • eval_author              作者评估表        │
└─────────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────────┐
│        Analysis Tables (分析表)              │
├─────────────────────────────────────────────┤
│ • rule_definition          规则定义表        │
│ • rule_stat                规则统计表        │
│ • rule_match               规则匹配表        │
└─────────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────────┐
│         ML Tables (机器学习表)              │
├─────────────────────────────────────────────┤
│ • model_run                模型运行表        │
└─────────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────────┐
│       Optimization Tables (优化表)          │
├─────────────────────────────────────────────┤
│ • bandit_arm_stat          Bandit统计表    │
│ • ai_prediction            AI预测表         │
└─────────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────────┐
│      Configuration Tables (配置表)          │
├─────────────────────────────────────────────┤
│ • sys_param                系统参数表        │
└─────────────────────────────────────────────┘
```

### 详细表结构

#### 1. draw_result - 开奖结果表

**表说明**: 存储每期的开奖号码结果

**DDL**:
```sql
CREATE TABLE draw_result (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    issue VARCHAR NOT NULL,
    draw_date DATE,
    front_nums INTEGER[] NOT NULL,
    back_nums INTEGER[] NOT NULL,
    raw_json JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    UNIQUE(game_code, issue)
);

CREATE INDEX idx_draw_game_issue ON draw_result(game_code, issue);
CREATE INDEX idx_draw_date ON draw_result(draw_date DESC);
```

**字段说明**:
| 字段       | 类型      | 约束     | 说明                      |
| ---------- | --------- | -------- | ------------------------- |
| id         | BIGSERIAL | PK       | 自增主键                  |
| game_code  | VARCHAR   | NOT NULL | 游戏代码（dlt=大乐透）    |
| issue      | VARCHAR   | NOT NULL | 期号（如 2026006）        |
| draw_date  | DATE      | NULLABLE | 开奖日期                  |
| front_nums | INTEGER[] | NOT NULL | 前区号码数组（通常5-6个） |
| back_nums  | INTEGER[] | NOT NULL | 后区号码数组（通常2个）   |
| raw_json   | JSONB     | NULLABLE | 原始响应JSON（用于审计）  |
| created_at | TIMESTAMP | DEFAULT  | 记录创建时间              |

**索引**:
- 复合唯一索引: (game_code, issue)
- 普通索引: game_code, issue
- 普通索引: draw_date DESC (用于查询最新期号)

**示例数据**:
```json
{
  "id": 1,
  "game_code": "dlt",
  "issue": "2026006",
  "draw_date": "2026-01-14",
  "front_nums": [3, 7, 15, 22, 28, 35],
  "back_nums": [5, 12],
  "raw_json": {...}
}
```

---

#### 2. author_prediction - 作者预测表

**表说明**: 存储专家的彩票预测

**DDL**:
```sql
CREATE TABLE author_prediction (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    issue VARCHAR NOT NULL,
    author_code VARCHAR NOT NULL,
    source VARCHAR NOT NULL,
    article_url TEXT,
    title TEXT,
    published_at TIMESTAMP WITH TIME ZONE,
    front_pool INTEGER[] NOT NULL,
    back_pool INTEGER[] NOT NULL,
    raw_text TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    UNIQUE(game_code, issue, author_code, source)
);

CREATE INDEX idx_pred_issue ON author_prediction(game_code, issue);
CREATE INDEX idx_pred_author ON author_prediction(author_code);
```

**字段说明**:
| 字段         | 类型      | 约束     | 说明                |
| ------------ | --------- | -------- | ------------------- |
| id           | BIGSERIAL | PK       | 自增主键            |
| game_code    | VARCHAR   | NOT NULL | 游戏代码            |
| issue        | VARCHAR   | NOT NULL | 期号                |
| author_code  | VARCHAR   | NOT NULL | 作者代码            |
| source       | VARCHAR   | NOT NULL | 来源（site17500等） |
| article_url  | TEXT      | NULLABLE | 原始文章URL         |
| title        | TEXT      | NULLABLE | 文章标题            |
| published_at | TIMESTAMP | NULLABLE | 发布时间            |
| front_pool   | INTEGER[] | NOT NULL | 前区候选号码池      |
| back_pool    | INTEGER[] | NOT NULL | 后区候选号码池      |
| raw_text     | TEXT      | NULLABLE | 原始文章文本        |
| created_at   | TIMESTAMP | DEFAULT  | 记录创建时间        |

**约束**:
- 复合唯一: (game_code, issue, author_code, source)

---

#### 3. eval_author - 作者评估表

**表说明**: 评估作者预测的准确性（开奖后）

**DDL**:
```sql
CREATE TABLE eval_author (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    issue VARCHAR NOT NULL,
    author_code VARCHAR NOT NULL,
    hit_front INTEGER NOT NULL,
    hit_back INTEGER NOT NULL,
    near_front INTEGER NOT NULL,
    near_back INTEGER NOT NULL,
    detail_json JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    UNIQUE(game_code, issue, author_code)
);

CREATE INDEX idx_eval_author ON eval_author(author_code, created_at DESC);
```

**字段说明**:
| 字段        | 类型      | 约束     | 说明                       |
| ----------- | --------- | -------- | -------------------------- |
| id          | BIGSERIAL | PK       | 自增主键                   |
| game_code   | VARCHAR   | NOT NULL | 游戏代码                   |
| issue       | VARCHAR   | NOT NULL | 期号                       |
| author_code | VARCHAR   | NOT NULL | 作者代码                   |
| hit_front   | INTEGER   | NOT NULL | 前区精准命中数             |
| hit_back    | INTEGER   | NOT NULL | 后区精准命中数             |
| near_front  | INTEGER   | NOT NULL | 前区接近（±1）命中数       |
| near_back   | INTEGER   | NOT NULL | 后区接近命中数             |
| detail_json | JSONB     | NOT NULL | 详细信息（中奖号码位置等） |
| created_at  | TIMESTAMP | DEFAULT  | 评估时间                   |

**detail_json示例**:
```json
{
  "hit_numbers_front": [7, 22],
  "hit_numbers_back": [5],
  "near_numbers_front": [8],
  "total_suggested": 11,
  "accuracy_rate": 0.36
}
```

---

#### 4. rule_definition - 规则定义表

**表说明**: 定义系统支持的规则类型及参数

**DDL**:
```sql
CREATE TABLE rule_definition (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    rule_code VARCHAR NOT NULL,
    level VARCHAR NOT NULL,
    description TEXT NOT NULL,
    params_json JSONB NOT NULL DEFAULT '{}',
    enabled BOOLEAN NOT NULL DEFAULT true,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE UNIQUE INDEX idx_rule_def_unique ON rule_definition(game_code, rule_code);
```

**字段说明**:
| 字段        | 类型      | 约束         | 说明                                   |
| ----------- | --------- | ------------ | -------------------------------------- |
| id          | BIGSERIAL | PK           | 自增主键                               |
| game_code   | VARCHAR   | NOT NULL     | 游戏代码                               |
| rule_code   | VARCHAR   | NOT NULL     | 规则代码（HIT/NEAR/BETWEEN/CONSENSUS） |
| level       | VARCHAR   | NOT NULL     | 证据级别（A/B/C）                      |
| description | TEXT      | NOT NULL     | 规则描述                               |
| params_json | JSONB     | DEFAULT      | 规则参数（JSON格式）                   |
| enabled     | BOOLEAN   | DEFAULT true | 是否启用                               |
| updated_at  | TIMESTAMP | DEFAULT      | 更新时间                               |

**预定义规则示例**:
```json
[
  {
    "game_code": "dlt",
    "rule_code": "HIT",
    "level": "A",
    "description": "作者预测号码精准出现在开奖结果中",
    "params_json": {"min_pool_size": 5},
    "enabled": true
  },
  {
    "game_code": "dlt",
    "rule_code": "NEAR",
    "level": "B",
    "description": "预测号码与开奖号码相差±1",
    "params_json": {"tolerance": 1},
    "enabled": true
  }
]
```

---

#### 5. rule_stat - 规则统计表

**表说明**: 存储规则的实时统计（支持度、成功率、权重）

**DDL**:
```sql
CREATE TABLE rule_stat (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    author_code VARCHAR,  -- NULL表示全局规则
    rule_code VARCHAR NOT NULL,
    support FLOAT NOT NULL DEFAULT 0.0,
    success FLOAT NOT NULL DEFAULT 0.0,
    weight FLOAT NOT NULL DEFAULT 0.0,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    UNIQUE(game_code, author_code, rule_code)
);

CREATE INDEX idx_rule_stat_game ON rule_stat(game_code);
CREATE INDEX idx_rule_stat_author ON rule_stat(author_code);
```

**字段说明**:
| 字段        | 类型      | 约束     | 说明                  |
| ----------- | --------- | -------- | --------------------- |
| id          | BIGSERIAL | PK       | 自增主键              |
| game_code   | VARCHAR   | NOT NULL | 游戏代码              |
| author_code | VARCHAR   | NULLABLE | 作者代码（NULL=全局） |
| rule_code   | VARCHAR   | NOT NULL | 规则代码              |
| support     | FLOAT     | NOT NULL | 支持度（样本覆盖数）  |
| success     | FLOAT     | NOT NULL | 成功数                |
| weight      | FLOAT     | NOT NULL | 权重（logit值）       |
| updated_at  | TIMESTAMP | DEFAULT  | 更新时间              |

**计算公式**:
```
成功率 p = (success + alpha) / (support + alpha + beta)
权重 w = logit(p) = log(p / (1-p))
```

**衰减策略**:
```
support_t = support_t-1 * decay_factor  # 默认0.98
success_t = success_t-1 * decay_factor
```

---

#### 6. rule_match - 规则匹配表

**表说明**: 记录某期期号中的规则匹配结果

**DDL**:
```sql
CREATE TABLE rule_match (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    issue VARCHAR NOT NULL,
    target_type VARCHAR NOT NULL,  -- 'front' / 'back'
    target_key VARCHAR NOT NULL,   -- 号码或作者代码
    matched_rules JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_rule_match_issue ON rule_match(game_code, issue);
```

**matched_rules示例**:
```json
{
  "target_key": "7",
  "target_type": "front",
  "rules": [
    {
      "rule_code": "HIT",
      "author_code": "author_001",
      "level": "A",
      "weight": 0.85
    },
    {
      "rule_code": "CONSENSUS",
      "author_code": null,
      "level": "B",
      "weight": 0.62
    }
  ]
}
```

---

#### 7. model_run - 模型运行表

**表说明**: 记录模型的训练运行信息

**DDL**:
```sql
CREATE TABLE model_run (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    area VARCHAR NOT NULL,  -- 'front' / 'back'
    version VARCHAR NOT NULL,
    train_end_issue VARCHAR,
    params_json JSONB NOT NULL,
    metrics_json JSONB NOT NULL,
    model_path TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_model_run_game ON model_run(game_code, area, created_at DESC);
```

**字段说明**:
| 字段            | 类型      | 约束     | 说明                   |
| --------------- | --------- | -------- | ---------------------- |
| id              | BIGSERIAL | PK       | 自增主键               |
| game_code       | VARCHAR   | NOT NULL | 游戏代码               |
| area            | VARCHAR   | NOT NULL | 预测区域（front/back） |
| version         | VARCHAR   | NOT NULL | 模型版本号             |
| train_end_issue | VARCHAR   | NULLABLE | 训练数据截止期号       |
| params_json     | JSONB     | NOT NULL | LightGBM训练参数       |
| metrics_json    | JSONB     | NOT NULL | 模型评估指标           |
| model_path      | TEXT      | NOT NULL | 模型文件路径           |
| created_at      | TIMESTAMP | DEFAULT  | 训练时间               |

**params_json示例**:
```json
{
  "num_leaves": 31,
  "learning_rate": 0.05,
  "n_estimators": 100,
  "max_depth": 7,
  "min_child_samples": 5
}
```

**metrics_json示例**:
```json
{
  "auc": 0.72,
  "accuracy": 0.68,
  "precision": 0.71,
  "recall": 0.65,
  "training_time_sec": 45.3,
  "samples_used": 500
}
```

---

#### 8. bandit_arm_stat - Bandit统计表

**表说明**: 存储各策略的Beta分布参数（Thompson Sampling）

**DDL**:
```sql
CREATE TABLE bandit_arm_stat (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    tier_code VARCHAR NOT NULL,  -- '15/6', '10/4', '7/2', '5/2'
    arm_code VARCHAR NOT NULL,   -- 策略代码
    alpha FLOAT NOT NULL DEFAULT 1.0,
    beta FLOAT NOT NULL DEFAULT 1.0,
    pulls BIGINT NOT NULL DEFAULT 0,
    reward_sum FLOAT NOT NULL DEFAULT 0.0,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    UNIQUE(game_code, tier_code, arm_code)
);

CREATE INDEX idx_bandit_arm ON bandit_arm_stat(game_code, tier_code);
```

**字段说明**:
| 字段       | 类型      | 约束        | 说明          |
| ---------- | --------- | ----------- | ------------- |
| id         | BIGSERIAL | PK          | 自增主键      |
| game_code  | VARCHAR   | NOT NULL    | 游戏代码      |
| tier_code  | VARCHAR   | NOT NULL    | 档位代码      |
| arm_code   | VARCHAR   | NOT NULL    | 策略代码      |
| alpha      | FLOAT     | DEFAULT 1.0 | Beta分布α参数 |
| beta       | FLOAT     | DEFAULT 1.0 | Beta分布β参数 |
| pulls      | BIGINT    | DEFAULT 0   | 总拉动次数    |
| reward_sum | FLOAT     | DEFAULT 0.0 | 累计奖励值    |
| updated_at | TIMESTAMP | DEFAULT     | 更新时间      |

**Thompson Sampling原理**:
```
初始化: alpha=1, beta=1 (均匀分布)

采样: θ ~ Beta(alpha, beta)

观测结果:
  如果获奖(命中号码): alpha += 1
  如果未获奖: beta += 1

估计: E[θ] = alpha / (alpha + beta)
```

---

#### 9. ai_prediction - AI预测表

**表说明**: 存储AI系统的预测结果（四档位）

**DDL**:
```sql
CREATE TABLE ai_prediction (
    id BIGSERIAL PRIMARY KEY,
    game_code VARCHAR NOT NULL,
    issue VARCHAR NOT NULL,
    tier_code VARCHAR NOT NULL,
    arm_code VARCHAR NOT NULL,
    front_pool INTEGER[] NOT NULL,
    back_pool INTEGER[] NOT NULL,
    tickets_json JSONB NOT NULL,
    evidence_json JSONB NOT NULL,
    recommended BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_ai_pred_issue ON ai_prediction(game_code, issue);
CREATE INDEX idx_ai_pred_recommended ON ai_prediction(recommended) WHERE recommended = true;
```

**字段说明**:
| 字段          | 类型      | 约束          | 说明       |
| ------------- | --------- | ------------- | ---------- |
| id            | BIGSERIAL | PK            | 自增主键   |
| game_code     | VARCHAR   | NOT NULL      | 游戏代码   |
| issue         | VARCHAR   | NOT NULL      | 期号       |
| tier_code     | VARCHAR   | NOT NULL      | 档位代码   |
| arm_code      | VARCHAR   | NOT NULL      | 策略代码   |
| front_pool    | INTEGER[] | NOT NULL      | 前区号码池 |
| back_pool     | INTEGER[] | NOT NULL      | 后区号码池 |
| tickets_json  | JSONB     | NOT NULL      | 注单信息   |
| evidence_json | JSONB     | NOT NULL      | 证据链     |
| recommended   | BOOLEAN   | DEFAULT false | 是否为推荐 |
| created_at    | TIMESTAMP | DEFAULT       | 预测时间   |

---

#### 10. sys_param - 系统参数表

**表说明**: 存储系统配置参数（动态配置）

**DDL**:
```sql
CREATE TABLE sys_param (
    id BIGSERIAL PRIMARY KEY,
    namespace VARCHAR NOT NULL,
    scope VARCHAR NOT NULL,
    key VARCHAR NOT NULL,
    value_json JSONB NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    UNIQUE(namespace, scope, key)
);

CREATE INDEX idx_sys_param ON sys_param(namespace, scope);
```

**字段说明**:
| 字段       | 类型      | 约束     | 说明                           |
| ---------- | --------- | -------- | ------------------------------ |
| id         | BIGSERIAL | PK       | 自增主键                       |
| namespace  | VARCHAR   | NOT NULL | 命名空间（如 rules, crawlers） |
| scope      | VARCHAR   | NOT NULL | 范围（如 dlt游戏代码）         |
| key        | VARCHAR   | NOT NULL | 参数键                         |
| value_json | JSONB     | NOT NULL | 参数值（JSON格式）             |
| updated_at | TIMESTAMP | DEFAULT  | 更新时间                       |

**参数示例**:
```sql
-- 规则加权参数
INSERT INTO sys_param VALUES 
(DEFAULT, 'rules', 'dlt', 'weighting', '{"alpha": 1.0, "beta": 3.0, "decay": 0.98}', DEFAULT);

-- 爬虫配置参数
INSERT INTO sys_param VALUES
(DEFAULT, 'crawlers', 'dlt', 'site17500', '{"enabled": true, "timeout": 30}', DEFAULT);

-- 特征工程参数
INSERT INTO sys_param VALUES
(DEFAULT, 'features', 'dlt', 'lookback_issues', '{"short_term": 20, "long_term": 100}', DEFAULT);
```

---

## 数据库初始化

### 初始化脚本位置
```
sql/001_init.sql
```

### 初始化流程

#### 1. Docker自动初始化
```bash
docker compose up -d
# docker-compose.yml 中配置：
# volumes:
#   - ./sql/001_init.sql:/docker-entrypoint-initdb.d/001_init.sql
```

#### 2. 手动初始化
```bash
# 连接到数据库
psql -h 127.0.0.1 -U lottery -d lottery_ai

# 执行初始化脚本
\i sql/001_init.sql
```

### 初始化内容
1. 创建所有表结构
2. 创建索引和约束
3. 初始化规则定义
4. 初始化系统参数
5. 创建初始用户/认证（可选）

---

## 环境配置

### 配置文件位置
```
.env
```

### 配置项说明

#### 数据库配置
```bash
# PostgreSQL连接字符串
# 格式: postgresql+psycopg://用户:密码@主机:端口/数据库
DATABASE_URL=postgresql+psycopg://lottery:lottery@127.0.0.1:5432/lottery_ai
```

**连接参数**:
| 参数   | 值         | 说明               |
| ------ | ---------- | ------------------ |
| 驱动   | psycopg    | PostgreSQL3驱动    |
| 用户   | lottery    | 数据库用户         |
| 密码   | lottery    | 数据库密码         |
| 主机   | 127.0.0.1  | 本地连接           |
| 端口   | 5432       | PostgreSQL默认端口 |
| 数据库 | lottery_ai | 数据库名称         |

**Docker环境连接字符串**:
```bash
# 如果使用 docker compose，主机为服务名
DATABASE_URL=postgresql+psycopg://lottery:lottery@postgres:5432/lottery_ai
```

#### 应用配置
```bash
# 应用时区
APP_TIMEZONE=Asia/Shanghai

# 是否启用定时任务调度
ENABLE_SCHEDULER=0  # 0=禁用, 1=启用

# 爬虫定时任务间隔（分钟）
SCHED_CRAWL_MINUTES=120

# 分析定时任务间隔（分钟）
SCHED_ANALYZE_MINUTES=180

# 模型存储目录
MODEL_DIR=./models

# 默认游戏代码
DEFAULT_GAME_CODE=dlt
```

### 配置示例

#### 开发环境
```bash
# .env.dev
DATABASE_URL=postgresql+psycopg://lottery:lottery@127.0.0.1:5432/lottery_ai_dev
APP_TIMEZONE=Asia/Shanghai
ENABLE_SCHEDULER=0
SCHED_CRAWL_MINUTES=120
SCHED_ANALYZE_MINUTES=180
MODEL_DIR=./models
DEFAULT_GAME_CODE=dlt
```

#### 生产环境
```bash
# .env.prod
DATABASE_URL=postgresql+psycopg://lottery:password@db.example.com:5432/lottery_ai
APP_TIMEZONE=Asia/Shanghai
ENABLE_SCHEDULER=1
SCHED_CRAWL_MINUTES=60
SCHED_ANALYZE_MINUTES=120
MODEL_DIR=/var/lottery_ai/models
DEFAULT_GAME_CODE=dlt
```

#### Docker环境
```bash
# .env.docker
DATABASE_URL=postgresql+psycopg://lottery:lottery@postgres:5432/lottery_ai
APP_TIMEZONE=Asia/Shanghai
ENABLE_SCHEDULER=1
SCHED_CRAWL_MINUTES=120
SCHED_ANALYZE_MINUTES=180
MODEL_DIR=/app/models
DEFAULT_GAME_CODE=dlt
```

---

## 系统参数

### 参数管理

所有系统参数存储在 `sys_param` 表中，可动态配置无需重启：

### 规则加权参数

```sql
SELECT * FROM sys_param 
WHERE namespace = 'rules' AND scope = 'dlt' AND key = 'weighting';

-- 返回结果:
-- {
--   "alpha": 1.0,      # 贝叶斯先验 - 正样本
--   "beta": 3.0,       # 贝叶斯先验 - 负样本
--   "decay": 0.98      # 权重衰减因子
-- }
```

**参数调整建议**:
- `alpha`: 越小越相信新数据（默认1.0，范围0.5-2.0）
- `beta`: 越大越保守（默认3.0，范围1.0-5.0）
- `decay`: 越小越快遗忘旧数据（默认0.98，范围0.9-0.99）

### 爬虫参数

```sql
SELECT * FROM sys_param 
WHERE namespace = 'crawlers' AND scope = 'dlt' AND key = 'site17500';

-- 返回结果:
-- {
--   "enabled": true,
--   "timeout": 30,
--   "max_retries": 3,
--   "backoff_factor": 1.5
-- }
```

### 特征工程参数

```sql
SELECT * FROM sys_param 
WHERE namespace = 'features' AND scope = 'dlt' AND key = 'lookback_issues';

-- 返回结果:
-- {
--   "short_term": 20,    # 短期窗口
--   "long_term": 100     # 长期窗口
-- }
```

### 参数更新

```python
# 通过代码更新参数
from infra.param_store import upsert_param

upsert_param(
    db, 
    namespace='rules',
    scope='dlt',
    key='weighting',
    value={'alpha': 1.0, 'beta': 3.0, 'decay': 0.98}
)
```

---

## 性能优化

### 索引策略

#### 现有索引
```sql
-- draw_result 表
CREATE INDEX idx_draw_game_issue ON draw_result(game_code, issue);
CREATE INDEX idx_draw_date ON draw_result(draw_date DESC);

-- author_prediction 表
CREATE INDEX idx_pred_issue ON author_prediction(game_code, issue);
CREATE INDEX idx_pred_author ON author_prediction(author_code);

-- 其他优化索引
CREATE INDEX idx_ai_pred_recommended ON ai_prediction(recommended) WHERE recommended = true;
CREATE INDEX idx_model_run_latest ON model_run(game_code, area, created_at DESC);
```

#### 建议添加的索引
```sql
-- 加速期号查询
CREATE INDEX idx_draw_latest ON draw_result(game_code, draw_date DESC NULLS LAST);

-- 加速规则统计查询
CREATE INDEX idx_rule_stat_weight ON rule_stat(game_code, weight DESC);

-- 加速评估查询
CREATE INDEX idx_eval_author_accuracy ON eval_author(author_code, created_at DESC);
```

### 查询优化

#### 避免全表扫描
```python
# 不推荐
draws = db.query(DrawResult).all()

# 推荐
draws = db.query(DrawResult).filter(
    DrawResult.game_code == 'dlt',
    DrawResult.draw_date >= yesterday
).all()
```

#### 使用分页
```python
# 分页查询
page = 1
page_size = 50
offset = (page - 1) * page_size

results = db.query(AiPrediction).filter(
    AiPrediction.game_code == 'dlt'
).offset(offset).limit(page_size).all()
```

### 连接池配置

```python
# infra/db.py
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,           # 池大小
    max_overflow=20,        # 溢出大小
    pool_pre_ping=True,     # 检查连接健康状态
    pool_recycle=3600,      # 回收时间（秒）
    echo=False              # 不输出SQL日志
)
```

### 批量操作优化

```python
# 批量插入
from sqlalchemy import insert

values = [
    {'game_code': 'dlt', 'issue': '2026006', ...},
    {'game_code': 'dlt', 'issue': '2026007', ...},
]

db.execute(insert(DrawResult), values)
db.commit()
```

---

## 备份和恢复

### 备份策略

#### 1. 定期完整备份
```bash
# 每日备份（使用pg_dump）
pg_dump -h 127.0.0.1 -U lottery -d lottery_ai \
    -F custom -f lottery_ai_$(date +%Y%m%d_%H%M%S).dump
```

#### 2. Docker备份
```bash
# 备份持久化数据卷
docker compose exec postgres pg_dump -U lottery -d lottery_ai > backup.sql

# 或使用docker volume
docker run --rm -v lottery_ai_db:/data -v $(pwd):/backup \
    postgres:15 tar czf /backup/db_backup.tar.gz /data
```

#### 3. 增量备份
```bash
# 使用pg_basebackup进行流式备份
pg_basebackup -h 127.0.0.1 -U lottery -D /backup_dir -Ft -z
```

### 恢复策略

#### 1. 从dump恢复
```bash
psql -h 127.0.0.1 -U lottery -d lottery_ai < lottery_ai_backup.sql
```

#### 2. 从custom格式恢复
```bash
pg_restore -h 127.0.0.1 -U lottery -d lottery_ai lottery_ai.dump
```

#### 3. Docker恢复
```bash
# 恢复到新数据库
cat backup.sql | docker compose exec -T postgres psql -U lottery -d lottery_ai
```

### 备份内容清单

应该备份的内容：
- ✅ 完整数据库（所有表）
- ✅ 模型文件（./models 目录）
- ✅ 配置文件（.env）
- ✅ 代码仓库（Git）

### 恢复验证

```sql
-- 验证表结构
\dt

-- 验证数据
SELECT COUNT(*) FROM draw_result;
SELECT COUNT(*) FROM author_prediction;
SELECT COUNT(*) FROM ai_prediction;

-- 验证索引
\di
```

### 备份计划

| 备份类型 | 频率     | 保留期   | 目标位置            |
| -------- | -------- | -------- | ------------------- |
| 完整备份 | 每天     | 30天     | /backup/full        |
| 增量备份 | 每小时   | 7天      | /backup/incremental |
| 模型备份 | 每次训练 | 永久保留 | /backup/models      |

---

## 故障排查

### 常见问题

#### Q1: 无法连接数据库
```bash
# 检查数据库服务
docker compose ps postgres

# 检查连接字符串
psql -h 127.0.0.1 -U lottery -d lottery_ai

# 查看连接日志
docker compose logs postgres
```

#### Q2: 表不存在
```sql
-- 查看所有表
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public';

-- 重新运行初始化脚本
\i sql/001_init.sql
```

#### Q3: 磁盘空间不足
```sql
-- 查看表大小
SELECT tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename))
FROM pg_tables 
WHERE schemaname = 'public' 
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- 清理过期数据（示例）
DELETE FROM ai_prediction 
WHERE created_at < NOW() - INTERVAL '90 days';

VACUUM ANALYZE;
```

#### Q4: 查询性能下降
```sql
-- 分析慢查询
EXPLAIN ANALYZE
SELECT * FROM draw_result WHERE game_code = 'dlt' ORDER BY draw_date DESC LIMIT 10;

-- 重建索引
REINDEX TABLE draw_result;

-- 更新统计信息
ANALYZE draw_result;
```

