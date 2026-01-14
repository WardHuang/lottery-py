# Lottery AI (E+F)：LightGBM + Thompson Sampling + 可解释规律

> 目标：爬取开奖 + 三位作者预测（可缺席）→ 入库（PostgreSQL）→ 每期评估差异 → 训练 LightGBM（号码级概率）→ 多档位输出（15/6、10/4、7/2、5/2）+ 10注 → Bandit 推荐档位/策略 → 开奖后回写 reward 更新策略。
>
> 说明：彩票近似随机，本项目不保证“就是开奖号码”。它做的是可解释、可复盘、可持续优化的闭环。

## 1）启动 PostgreSQL（自动建表+seed 参数）
```bash
docker compose up -d
```

## 2）安装依赖 & 配置环境
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

## 3）启动 API
```bash
uvicorn app.api:app --reload --port 8000
```

## 4）常用接口
### 抓作者预测（17500）
```bash
curl -X POST http://127.0.0.1:8000/crawl/authors/dlt
```

### 抓开奖（体彩大乐透）
```bash
curl -X POST http://127.0.0.1:8000/crawl/draws/dlt
```

### 评估某一期（需要该期已开奖）
```bash
curl -X POST http://127.0.0.1:8000/analyze/dlt/2026006
```

### 预测某一期（通常是下一期：有作者预测但未开奖）
```bash
curl -X POST http://127.0.0.1:8000/predict/dlt/2026007
```

返回：四档位号池/注单/证据链 + bandit 推荐档位。

## 5）重要规则
- 15/6、10/4、7/2 档位默认各 10 注。
- 5/2 档位只能生成 1 注（组合数为 1）。
- 输出中每个号码都会给出规则证据（A/B/C 级别）。

