# Lottery AI 项目详细介绍

## 项目概述

**Lottery AI** 是一个智能彩票预测与优化系统，采用 **LightGBM + Thompson Sampling + 可解释规律引擎** 的架构。项目目标是通过爬取开奖结果和多位专家预测，结合机器学习模型和多臂老虎机算法，为用户提供可解释、可复盘、可持续优化的彩票预测方案。

### 核心特性
- 🎯 **自动爬虫**：定期爬取开奖结果和作者预测
- 🧠 **机器学习**：基于LightGBM的号码级概率预测
- 📊 **规则引擎**：可解释的规则匹配和权重更新
- 🤖 **多臂优化**：Thompson Sampling 算法推荐最优档位
- 📈 **自适应学习**：开奖后回写rewards，持续优化策略
- 🔄 **闭环系统**：爬虫→入库→评估→训练→预测→优化

### 重要声明
> ⚠️ 彩票具有近似随机性，本项目不保证预测结果就是开奖号码。
> 
> 它提供的是可解释、可复盘、可持续优化的闭环系统。

---

## 技术架构

### 系统架构图
```
┌─────────────────────────────────────────────────────────────────┐
│                    Lottery AI System                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 1. Data Collection Layer (爬虫层)                        │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ - DrawCollector (draws/*.py)    开奖结果爬虫             │   │
│  │ - AuthorCollector (authors/*.py) 作者预测爬虫             │   │
│  │ - Schedule Task              定时任务                    │   │
│  └──────────────────────────────────────────────────────────┘   │
│                          ⬇ 入库                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 2. Data Storage Layer (数据存储层)                       │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ - PostgreSQL Database                                    │   │
│  │ - DrawResult 开奖结果表                                  │   │
│  │ - AuthorPrediction 作者预测表                            │   │
│  │ - RuleDefinition/RuleStat 规则库                         │   │
│  │ - ModelRun 模型运行信息                                  │   │
│  │ - BanditArmStat Bandit统计信息                           │   │
│  └──────────────────────────────────────────────────────────┘   │
│                          ⬇ 处理                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 3. Analysis & ML Layer (分析与机器学习层)                │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ - RuleEngine (rule_engine.py)   规则匹配与权重更新       │   │
│  │ - RuleEvaluator (evaluator.py)  规则评估                │   │
│  │ - FeatureBuilder (feature_builder.py) 特征工程           │   │
│  │ - LightGBM Trainer (lgbm_trainer.py) 模型训练            │   │
│  │ - LightGBM Predictor (lgbm_predictor.py) 概率预测        │   │
│  └──────────────────────────────────────────────────────────┘   │
│                          ⬇ 优化                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 4. Optimization Layer (优化层)                           │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ - TicketOptimizer (ticket_optimizer.py) 注单生成         │   │
│  │ - TierManager (tiers.py) 档位管理                        │   │
│  │ - BanditPolicy (policy.py) Thompson Sampling             │   │
│  │ - Explainer (explain.py) 决策解释                        │   │
│  └──────────────────────────────────────────────────────────┘   │
│                          ⬇ 输出                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 5. API Layer (接口层)                                    │   │
│  ├──────────────────────────────────────────────────────────┤   │
│  │ - FastAPI RESTful 接口                                   │   │
│  │ - Health Check, Crawl, Analyze, Predict                 │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### 模块说明

#### 1. **collector** - 数据收集模块
- **draws/** - 开奖结果爬虫
  - `cwl.py` - 体彩大乐透爬虫（福彩双色球）
  - `sporttery.py` - 体彩数据爬虫
  
- **authors/** - 专家预测爬虫  
  - `site17500.py` - 17500网站爬虫

#### 2. **infra** - 基础设施层
- `db.py` - 数据库连接管理（SQLAlchemy）
- `models.py` - 数据模型定义（ORM）
- `repos.py` - 数据访问接口（DAO）
- `param_store.py` - 参数存储（配置管理）

#### 3. **analysis** - 分析引擎
- `rule_engine.py` - 规则匹配与权重更新
  - 支持 HIT（精准命中）、NEAR（接近）、BETWEEN（区间）
  - 支持 CONSENSUS（共识）规则
  - 支持权重衰减和更新
  
- `evaluator.py` - 规则评估
  - 评估作者预测的准确性
  - 计算规则的支持度和成功率

#### 4. **ml** - 机器学习模块
- `lgbm_trainer.py` - LightGBM模型训练
  - 支持前区和后区分别训练
  - 使用历史开奖数据和特征工程
  
- `lgbm_predictor.py` - 概率预测
  - 预测号码在前区/后区出现的概率
  
- `model_store.py` - 模型存储管理
  - 支持模型版本管理

#### 5. **features** - 特征工程
- `feature_builder.py` - 特征构建
  - 基于历史开奖数据和规则匹配生成特征
  - 支持统计特征（出现频率、周期性等）

#### 6. **predictor** - 预测与优化
- `ticket_optimizer.py` - 注单优化
  - 根据概率生成不同档位的注单
  - 支持多档位：15/6、10/4、7/2、5/2
  
- `tiers.py` - 档位管理
  - 定义和管理彩票档位
  
- `explain.py` - 决策解释
  - 为每个号码提供规则证据
  - 支持证据分级（A/B/C）

#### 7. **bandit** - 多臂老虎机
- `policy.py` - Thompson Sampling 策略
  - 使用Beta分布采样
  - 推荐最优档位和策略
  
- `arms.py` - 臂定义
  - 定义不同的策略组合

#### 8. **app** - 应用层
- `api.py` - FastAPI 应用
  - 定义RESTful接口
  
- `services.py` - 业务逻辑
  - 爬虫、分析、预测服务
  
- `scheduler.py` - 定时任务
  - APScheduler 调度任务
  
- `settings.py` - 配置管理
  - 环境变量和配置读取

---

## 数据模型

### 核心数据表

#### 1. **draw_result** - 开奖结果表
| 字段       | 类型           | 说明                        |
| ---------- | -------------- | --------------------------- |
| id         | BigInteger     | 主键                        |
| game_code  | String         | 游戏代码（如 'dlt' 大乐透） |
| issue      | String         | 期号                        |
| draw_date  | Date           | 开奖日期                    |
| front_nums | ARRAY(Integer) | 前区号码数组                |
| back_nums  | ARRAY(Integer) | 后区号码数组                |
| raw_json   | JSONB          | 原始响应JSON                |

#### 2. **author_prediction** - 作者预测表
| 字段        | 类型           | 说明       |
| ----------- | -------------- | ---------- |
| id          | BigInteger     | 主键       |
| game_code   | String         | 游戏代码   |
| issue       | String         | 期号       |
| author_code | String         | 作者代码   |
| source      | String         | 数据来源   |
| article_url | Text           | 文章URL    |
| title       | Text           | 文章标题   |
| front_pool  | ARRAY(Integer) | 前区候选池 |
| back_pool   | ARRAY(Integer) | 后区候选池 |

#### 3. **rule_definition** - 规则定义表
| 字段        | 类型       | 说明              |
| ----------- | ---------- | ----------------- |
| id          | BigInteger | 主键              |
| game_code   | String     | 游戏代码          |
| rule_code   | String     | 规则代码          |
| level       | String     | 规则级别（A/B/C） |
| description | Text       | 规则描述          |
| params_json | JSONB      | 规则参数          |
| enabled     | Boolean    | 是否启用          |

#### 4. **rule_stat** - 规则统计表
| 字段        | 类型   | 说明                   |
| ----------- | ------ | ---------------------- |
| game_code   | String | 游戏代码               |
| author_code | String | 作者代码（NULL为全局） |
| rule_code   | String | 规则代码               |
| support     | Float  | 支持度                 |
| success     | Float  | 成功率                 |
| weight      | Float  | 权重（logit值）        |

#### 5. **ai_prediction** - AI预测表
| 字段          | 类型           | 说明         |
| ------------- | -------------- | ------------ |
| id            | BigInteger     | 主键         |
| game_code     | String         | 游戏代码     |
| issue         | String         | 期号         |
| tier_code     | String         | 档位代码     |
| arm_code      | String         | 策略代码     |
| front_pool    | ARRAY(Integer) | 前区候选号码 |
| back_pool     | ARRAY(Integer) | 后区候选号码 |
| tickets_json  | JSONB          | 生成的注单   |
| evidence_json | JSONB          | 证据链       |
| recommended   | Boolean        | 是否为推荐   |

#### 6. **bandit_arm_stat** - Bandit统计表
| 字段       | 类型       | 说明         |
| ---------- | ---------- | ------------ |
| game_code  | String     | 游戏代码     |
| tier_code  | String     | 档位代码     |
| arm_code   | String     | 策略代码     |
| alpha      | Float      | Beta分布参数 |
| beta       | Float      | Beta分布参数 |
| pulls      | BigInteger | 拉动次数     |
| reward_sum | Float      | 累计奖励     |

---

## 业务流程

### 1. 数据采集流程
```
定时任务 
  └─→ crawl/draws/{game_code}
      └─→ DrawCollector.fetch()
          └─→ 解析开奖结果
              └─→ 保存到 draw_result 表

定时任务
  └─→ crawl/authors/{game_code}
      └─→ AuthorCollector.fetch()
          └─→ 解析作者预测
              └─→ 保存到 author_prediction 表
```

### 2. 评估流程
```
某期已开奖
  └─→ analyze/{game_code}/{issue}
      └─→ RuleEvaluator.evaluate()
          ├─→ 计算作者命中率
          │   └─→ 保存到 eval_author 表
          ├─→ 更新规则权重
          │   └─→ RuleEngine.update_rule_weights()
          │       └─→ 保存到 rule_stat 表
          └─→ 生成规则匹配结果
              └─→ 保存到 rule_match 表
```

### 3. 预测流程
```
尚未开奖的期号
  └─→ predict/{game_code}/{issue}
      ├─→ 生成特征
      │   └─→ FeatureBuilder.build_features_for_issue()
      ├─→ 加载LightGBM模型
      │   └─→ ModelStore.load_model()
      ├─→ 预测概率
      │   └─→ LightGBMPredictor.predict_probs()
      ├─→ 生成注单
      │   └─→ TicketOptimizer.generate_tickets()
      │       ├─→ 15/6档位：10注
      │       ├─→ 10/4档位：10注
      │       ├─→ 7/2档位：10注
      │       └─→ 5/2档位：1注
      ├─→ 生成证据链
      │   └─→ Explainer.explain_prediction()
      ├─→ 加载Bandit统计
      │   └─→ repos.list_bandit_arm_stats()
      ├─→ Thompson Sampling采样
      │   └─→ BanditPolicy.pick_recommended()
      ├─→ 保存预测结果
      │   └─→ 保存到 ai_prediction 表
      └─→ 返回四档位+推荐档位
```

### 4. 反馈学习流程
```
开奖后收到开奖结果
  └─→ 回写 bandit_arm_stat
      ├─→ 计算 reward（命中数）
      ├─→ 更新 alpha/beta 参数
      │   └─→ Beta分布更新
      └─→ 重新计算Thompson Sampling概率

下一次预测
  └─→ 根据更新后的 alpha/beta 采样
      └─→ 推荐更优的策略
```

---

## 核心算法

### 1. LightGBM 概率预测
- **输入**：历史号码出现特征（频率、周期、间隔等）
- **输出**：号码在前/后区出现的概率
- **特点**：
  - 前区和后区分别训练独立模型
  - 使用梯度提升树的可解释性
  - 支持特征重要性分析

### 2. Thompson Sampling 策略优化
基于Beta-Binomial共轭模型：
```
初始状态：
  alpha = 1, beta = 1  (Beta(1,1) 为均匀分布)

观测到成功/失败：
  成功 k 次（命中号码）：
    alpha ← alpha + k
  失败 n-k 次（未命中）：
    beta ← beta + (n-k)

采样：
  θ ~ Beta(alpha, beta)
  使用采样的 θ 评估策略价值
  选择 θ 最大的策略
```

### 3. 规则引擎
**支持规则类型**：
- **HIT**：作者预测的号码精准出现
- **NEAR**：预测号码与开奖号码接近（±1）
- **BETWEEN**：号码在预测区间内
- **CONSENSUS**：多个作者共同推荐

**规则权重计算**：
```
成功率 p = (success + alpha) / (support + alpha + beta)
权重 w = logit(p) = log(p / (1-p))
衰减：support_t = support_t-1 * decay
```

---

## 档位设计

| 档位 | 代码 | 前区选择 | 后区选择  | 注单数 | 说明             |
| ---- | ---- | -------- | --------- | ------ | ---------------- |
| 一档 | 15/6 | 15个号   | 全选(6个) | 10     | 风险小，覆盖广   |
| 二档 | 10/4 | 10个号   | 全选(6个) | 10     | 风险中等         |
| 三档 | 7/2  | 7个号    | 全选(6个) | 10     | 风险较高         |
| 四档 | 5/2  | 5个号    | 全选(6个) | 1      | 风险最高，最精准 |

**生成规则**：
- 高概率优先选择
- 满足最少号码要求
- 支持手动调整

---

## 环境配置

### 必需环境
- Python 3.9+
- PostgreSQL 12+
- 网络连接（用于爬虫）

### 依赖包
```
fastapi==0.115.6           # Web框架
uvicorn==0.30.6            # ASGI服务器
beautifulsoup4==4.12.3     # HTML解析
lightgbm==4.5.0            # 机器学习
pandas==2.2.3              # 数据处理
numpy==2.1.3               # 数值计算
scikit-learn==1.5.2        # 机器学习工具
SQLAlchemy==2.0.36         # ORM框架
psycopg==3.2.3             # PostgreSQL驱动
APScheduler==3.10.4        # 任务调度
```

### 配置文件
```bash
# .env
DATABASE_URL=postgresql+psycopg://lottery:lottery@127.0.0.1:5432/lottery_ai
APP_TIMEZONE=Asia/Shanghai
ENABLE_SCHEDULER=1
SCHED_CRAWL_MINUTES=120
SCHED_ANALYZE_MINUTES=180
MODEL_DIR=./models
DEFAULT_GAME_CODE=dlt
```

---

## 启动步骤

### 1. 启动数据库
```bash
docker compose up -d
# 自动执行 sql/001_init.sql 建表和初始化
```

### 2. 安装依赖
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. 配置环境
```bash
cp .env.example .env
# 根据需要修改 .env 文件
```

### 4. 启动API服务
```bash
uvicorn app.api:app --reload --port 8000
```

### 5. 验证健康状态
```bash
curl http://127.0.0.1:8000/health
# 返回: {"ok": true}
```

---

## 使用示例

### 1. 爬取开奖结果
```bash
curl -X POST http://127.0.0.1:8000/crawl/draws/dlt
```

### 2. 爬取作者预测
```bash
curl -X POST http://127.0.0.1:8000/crawl/authors/dlt
```

### 3. 分析已开奖期号
```bash
curl -X POST http://127.0.0.1:8000/analyze/dlt/2026006
```

### 4. 预测未开奖期号
```bash
curl -X POST http://127.0.0.1:8000/predict/dlt/2026007
```

### 5. 查询开奖结果
```bash
curl http://127.0.0.1:8000/draw/dlt/2026006
```

### 6. 查询作者预测
```bash
curl http://127.0.0.1:8000/authors/dlt/2026007
```

### 7. 查询AI预测
```bash
curl http://127.0.0.1:8000/ai/dlt/2026007
```

---

## 扩展性设计

### 支持多个彩种
- 目前配置为大乐透（dlt）
- 支持扩展福彩双色球、体彩排列等
- 通过 `game_code` 参数控制

### 支持多个作者源
- 当前支持17500网站
- 可在 `collector/authors/` 添加新爬虫
- 自动整合到规则引擎

### 支持自定义规则
- 规则定义存储在数据库中
- 支持动态启用/禁用
- 支持自定义参数

### 模型持久化
- 模型存储在文件系统
- 支持版本管理
- 支持灰度发布

---

## 性能指标

### 数据库
- 使用PostgreSQL JSONB存储灵活数据
- 使用ARRAY类型存储号码数据
- 建立复合唯一约束防止重复

### 机器学习
- LightGBM 支持多线程并行
- 特征构建支持增量更新
- 模型加载使用joblib序列化

### API服务
- FastAPI 异步支持
- 数据库连接池管理
- 支持水平扩展

---

## 常见问题

**Q1: 预测准确度如何？**
A: 彩票具有随机性。系统通过规则引擎和机器学习提高概率预测精度，配合Thompson Sampling优化策略推荐。具体准确度取决于数据质量和规则定义。

**Q2: 如何训练模型？**
A: 预测接口会自动触发模型训练（如果没有可用模型）。也可以调用相关培训接口手动训练。

**Q3: 规则权重如何更新？**
A: 每次期号开奖后，分析接口会自动更新规则权重。权重基于规则的历史命中率，采用贝叶斯更新。

**Q4: 如何解释预测结果？**
A: 每个预测结果都包含证据链（evidence_json），标注每个号码的匹配规则和证据级别。

**Q5: 支持哪些彩票游戏？**
A: 目前主要支持体彩大乐透（dlt）。系统架构支持扩展到其他彩种。

---

## 许可证
MIT License

## 作者
LotteryAI Team
