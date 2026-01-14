# Lottery AI - API 接口文档

## 基本信息

- **基础URL**: `http://127.0.0.1:8000`
- **服务框架**: FastAPI
- **请求方式**: RESTful
- **响应格式**: JSON
- **认证**: 无（可扩展）
- **超时时间**: 默认（可根据操作调整）

---

## 接口列表

### 1. 健康检查

#### 接口信息
- **端点**: `GET /health`
- **描述**: 检查服务是否正常运行
- **认证**: 无

#### 请求示例
```bash
curl -X GET http://127.0.0.1:8000/health
```

#### 响应示例
```json
{
  "ok": true
}
```

#### 响应说明
| 字段 | 类型    | 说明                   |
| ---- | ------- | ---------------------- |
| ok   | boolean | 服务状态，true表示正常 |

---

## 数据采集接口

### 2. 爬取开奖结果

#### 接口信息
- **端点**: `POST /crawl/draws/{game_code}`
- **描述**: 爬取指定彩种的最新开奖结果
- **认证**: 无
- **处理时间**: 3-10秒（取决于网络）

#### 路径参数
| 参数      | 类型   | 必需 | 说明     | 示例           |
| --------- | ------ | ---- | -------- | -------------- |
| game_code | string | ✓    | 游戏代码 | `dlt` (大乐透) |

#### 请求示例
```bash
curl -X POST http://127.0.0.1:8000/crawl/draws/dlt
```

#### 响应示例 - 成功
```json
{
  "ok": true,
  "message": "Successfully fetched 1 new draws for dlt",
  "count": 1,
  "issues": [
    {
      "issue": "2026006",
      "draw_date": "2026-01-14",
      "front_nums": [3, 7, 15, 22, 28, 35],
      "back_nums": [5, 12]
    }
  ]
}
```

#### 响应示例 - 失败
```json
{
  "ok": false,
  "error": "Network error or parsing failed",
  "detail": "Connection timeout"
}
```

#### 响应说明
| 字段    | 类型    | 说明                   |
| ------- | ------- | ---------------------- |
| ok      | boolean | 操作是否成功           |
| message | string  | 成功消息               |
| count   | int     | 新增开奖期数           |
| issues  | array   | 开奖期数详情           |
| error   | string  | 错误信息（失败时存在） |

#### 注意事项
- 会自动检测重复期号，避免重复爬取
- 数据存储在 `draw_result` 表
- 前区通常5-6个号码，后区通常2个号码（大乐透）

---

### 3. 爬取作者预测

#### 接口信息
- **端点**: `POST /crawl/authors/{game_code}`
- **描述**: 爬取指定彩种的专家预测
- **认证**: 无
- **处理时间**: 5-30秒（取决于数据量）

#### 路径参数
| 参数      | 类型   | 必需 | 说明     | 示例               |
| --------- | ------ | ---- | -------- | ------------------ |
| game_code | string | ✓    | 游戏代码 | `dlt` (目前仅支持) |

#### 请求示例
```bash
curl -X POST http://127.0.0.1:8000/crawl/authors/dlt
```

#### 响应示例 - 成功
```json
{
  "ok": true,
  "message": "Successfully fetched 15 author predictions for dlt",
  "count": 15,
  "predictions": [
    {
      "issue": "2026007",
      "author_code": "author_001",
      "source": "site17500",
      "title": "2026007期大乐透预测分析",
      "url": "http://example.com/article/12345",
      "published_at": "2026-01-13T15:30:00",
      "front_pool": [1, 5, 8, 12, 15, 22, 28, 32, 35],
      "back_pool": [1, 3, 5, 8, 12]
    }
  ]
}
```

#### 响应示例 - 失败
```json
{
  "ok": false,
  "error": "Author crawler not configured",
  "detail": "Only dlt author crawler is configured (17500). Extend via sys_param."
}
```

#### 响应说明
| 字段        | 类型    | 说明                   |
| ----------- | ------- | ---------------------- |
| ok          | boolean | 操作是否成功           |
| message     | string  | 成功消息               |
| count       | int     | 爬取的预测数           |
| predictions | array   | 预测详情数组           |
| error       | string  | 错误信息（失败时存在） |

#### 嵌套字段说明
预测详情对象：
| 字段         | 类型     | 说明                       |
| ------------ | -------- | -------------------------- |
| issue        | string   | 期号                       |
| author_code  | string   | 作者代码                   |
| source       | string   | 数据来源（如 site17500）   |
| title        | string   | 文章标题                   |
| url          | string   | 文章链接                   |
| published_at | datetime | 发布时间                   |
| front_pool   | array    | 前区候选号码（通常9-11个） |
| back_pool    | array    | 后区候选号码（通常4-6个）  |

#### 注意事项
- 目前仅支持大乐透（dlt）
- 数据来源为17500网站（可扩展）
- 会自动检测重复，相同作者同期号只保存一份
- 预测可能包含多个候选号码（不是最终答案）

---

## 分析接口

### 4. 分析已开奖期号

#### 接口信息
- **端点**: `POST /analyze/{game_code}/{issue}`
- **描述**: 分析某期已开奖的结果，评估规则准确性，更新权重
- **认证**: 无
- **处理时间**: 1-3秒
- **前置条件**: 该期号必须已开奖（需存在于 `draw_result` 表）

#### 路径参数
| 参数      | 类型   | 必需 | 说明     | 示例      |
| --------- | ------ | ---- | -------- | --------- |
| game_code | string | ✓    | 游戏代码 | `dlt`     |
| issue     | string | ✓    | 期号     | `2026006` |

#### 请求示例
```bash
curl -X POST http://127.0.0.1:8000/analyze/dlt/2026006
```

#### 响应示例 - 成功
```json
{
  "ok": true,
  "game_code": "dlt",
  "issue": "2026006",
  "draw_nums": {
    "front": [3, 7, 15, 22, 28, 35],
    "back": [5, 12]
  },
  "author_evaluations": [
    {
      "author_code": "author_001",
      "hit_front": 2,
      "hit_back": 1,
      "near_front": 1,
      "near_back": 0,
      "accuracy": 0.75
    }
  ],
  "rule_updates": {
    "HIT": {
      "updated_count": 3,
      "avg_weight": 0.45
    },
    "NEAR": {
      "updated_count": 2,
      "avg_weight": 0.22
    },
    "CONSENSUS": {
      "updated_count": 1,
      "avg_weight": 0.68
    }
  },
  "summary": {
    "total_authors": 5,
    "avg_accuracy": 0.64,
    "best_author": "author_003",
    "best_accuracy": 0.88
  }
}
```

#### 响应示例 - 失败（期号未开奖）
```json
{
  "ok": false,
  "error": "Issue not found or not drawn yet",
  "issue": "2026007"
}
```

#### 响应说明
| 字段               | 类型    | 说明                  |
| ------------------ | ------- | --------------------- |
| ok                 | boolean | 操作是否成功          |
| game_code          | string  | 游戏代码              |
| issue              | string  | 期号                  |
| draw_nums          | object  | 开奖号码（前区/后区） |
| author_evaluations | array   | 各作者的评估结果      |
| rule_updates       | object  | 规则权重更新统计      |
| summary            | object  | 分析摘要              |

#### 嵌套说明

**author_evaluations数组元素**：
| 字段        | 类型   | 说明                 |
| ----------- | ------ | -------------------- |
| author_code | string | 作者代码             |
| hit_front   | int    | 前区精准命中数       |
| hit_back    | int    | 后区精准命中数       |
| near_front  | int    | 前区接近（±1）命中数 |
| near_back   | int    | 后区接近命中数       |
| accuracy    | float  | 准确率（0-1）        |

**rule_updates对象**：
每种规则类型（HIT/NEAR/BETWEEN/CONSENSUS）包含：
| 字段          | 类型  | 说明         |
| ------------- | ----- | ------------ |
| updated_count | int   | 更新的规则数 |
| avg_weight    | float | 平均权重     |

#### 业务逻辑
1. 查询期号的开奖号码
2. 查询该期所有作者的预测
3. 计算命中率（精准、接近、区间）
4. 存储评估结果到 `eval_author` 表
5. 更新规则权重（支持衰减）
6. 存储规则匹配结果到 `rule_match` 表

#### 注意事项
- 必须等到期号开奖后才能分析
- 分析过多次会累积权重（支持衰减避免过老数据影响）
- 规则权重使用贝叶斯更新机制

---

## 预测接口

### 5. 预测未开奖期号

#### 接口信息
- **端点**: `POST /predict/{game_code}/{issue}`
- **描述**: 预测某期彩票的开奖号码，返回四档位注单和推荐档位
- **认证**: 无
- **处理时间**: 2-5秒
- **前置条件**: 
  - 该期号不能已开奖
  - 应该存在该期的作者预测数据
  - 模型应该已训练（不存在时自动触发）

#### 路径参数
| 参数      | 类型   | 必需 | 说明     | 示例      |
| --------- | ------ | ---- | -------- | --------- |
| game_code | string | ✓    | 游戏代码 | `dlt`     |
| issue     | string | ✓    | 期号     | `2026007` |

#### 请求示例
```bash
curl -X POST http://127.0.0.1:8000/predict/dlt/2026007
```

#### 响应示例 - 成功
```json
{
  "ok": true,
  "game_code": "dlt",
  "issue": "2026007",
  "model_version": "v1_front_2026006",
  "prediction_time": "2026-01-14T15:30:00",
  "tiers": [
    {
      "tier_code": "15/6",
      "description": "风险小，覆盖广",
      "front_count": 15,
      "back_count": 6,
      "tickets_count": 10,
      "front_pool": [1, 3, 5, 7, 8, 12, 15, 18, 22, 25, 28, 32, 35, 36, 43],
      "back_pool": [1, 3, 5, 6, 8, 12],
      "tickets": [
        ["1", "3", "5", "7", "8", "12", "1", "3"],
        ["3", "5", "7", "8", "12", "15", "1", "3"]
      ],
      "evidence": {
        "1": {
          "rules": [
            {
              "rule_code": "HIT",
              "level": "A",
              "weight": 0.85,
              "description": "高频命中号码"
            }
          ],
          "confidence": 0.87
        },
        "3": {
          "rules": [
            {
              "rule_code": "CONSENSUS",
              "level": "B",
              "weight": 0.62,
              "description": "多作者共识"
            }
          ],
          "confidence": 0.64
        }
      }
    },
    {
      "tier_code": "10/4",
      "description": "风险中等",
      "front_count": 10,
      "back_count": 6,
      "tickets_count": 10,
      "front_pool": [1, 5, 8, 12, 15, 22, 28, 32, 35, 43],
      "back_pool": [1, 3, 5, 6, 8, 12],
      "tickets": [
        ["1", "5", "8", "12", "15", "22", "1", "3"]
      ],
      "evidence": {}
    },
    {
      "tier_code": "7/2",
      "description": "风险较高",
      "front_count": 7,
      "back_count": 6,
      "tickets_count": 10,
      "front_pool": [1, 5, 8, 15, 22, 35, 43],
      "back_pool": [1, 3, 5, 6, 8, 12],
      "tickets": [],
      "evidence": {}
    },
    {
      "tier_code": "5/2",
      "description": "风险最高，最精准",
      "front_count": 5,
      "back_count": 6,
      "tickets_count": 1,
      "front_pool": [1, 8, 15, 22, 35],
      "back_pool": [1, 3, 5, 6, 8, 12],
      "tickets": [
        ["1", "8", "15", "22", "35", "1", "3"]
      ],
      "evidence": {}
    }
  ],
  "recommendation": {
    "recommended_tier": "10/4",
    "recommended_arm": "strategy_002",
    "bandit_sampled_value": 0.78,
    "reason": "Thompson Sampling recommends tier 10/4 based on historical reward distribution"
  },
  "statistics": {
    "author_predictions_count": 8,
    "avg_author_front_pool_size": 9.5,
    "avg_author_back_pool_size": 4.2,
    "rule_matching_count": 23,
    "total_evidence_confidence": 0.71
  }
}
```

#### 响应示例 - 失败（未开奖期号不存在预测）
```json
{
  "ok": false,
  "error": "Not enough author predictions for issue 2026007",
  "required": 3,
  "available": 1
}
```

#### 响应说明

**顶层字段**：
| 字段            | 类型     | 说明           |
| --------------- | -------- | -------------- |
| ok              | boolean  | 操作是否成功   |
| game_code       | string   | 游戏代码       |
| issue           | string   | 期号           |
| model_version   | string   | 使用的模型版本 |
| prediction_time | datetime | 预测时间       |
| tiers           | array    | 四档位预测详情 |
| recommendation  | object   | Bandit推荐结果 |
| statistics      | object   | 预测统计信息   |

**tiers数组元素**（档位详情）：
| 字段          | 类型   | 说明                             |
| ------------- | ------ | -------------------------------- |
| tier_code     | string | 档位代码（15/6、10/4、7/2、5/2） |
| description   | string | 档位描述                         |
| front_count   | int    | 前区号码数                       |
| back_count    | int    | 后区号码数（通常为6）            |
| tickets_count | int    | 生成的注单数                     |
| front_pool    | array  | 前区候选号码                     |
| back_pool     | array  | 后区候选号码                     |
| tickets       | array  | 具体注单（号码组合）             |
| evidence      | object | 证据链（每个号码的规则匹配）     |

**evidence对象示例**：
```
{
  "1": {              # 号码
    "rules": [        # 匹配的规则
      {
        "rule_code": "HIT",
        "level": "A",  # 证据级别：A（高）/B（中）/C（低）
        "weight": 0.85,
        "description": "高频命中号码"
      }
    ],
    "confidence": 0.87  # 综合置信度
  }
}
```

**recommendation对象**：
| 字段                 | 类型   | 说明                    |
| -------------------- | ------ | ----------------------- |
| recommended_tier     | string | 推荐档位代码            |
| recommended_arm      | string | 推荐策略代码            |
| bandit_sampled_value | float  | Thompson Sampling采样值 |
| reason               | string | 推荐原因                |

**statistics对象**：
| 字段                       | 类型  | 说明               |
| -------------------------- | ----- | ------------------ |
| author_predictions_count   | int   | 作者预测数         |
| avg_author_front_pool_size | float | 作者前区平均池大小 |
| avg_author_back_pool_size  | float | 作者后区平均池大小 |
| rule_matching_count        | int   | 规则匹配数         |
| total_evidence_confidence  | float | 总体证据置信度     |

#### 档位说明
| 档位 | 前区   | 后区    | 注单数 | 风险  | 说明                      |
| ---- | ------ | ------- | ------ | ----- | ------------------------- |
| 15/6 | 选15个 | 全选6个 | 10     | ⭐     | 风险最小，中奖率最高      |
| 10/4 | 选10个 | 全选6个 | 10     | ⭐⭐    | 风险中等，平衡方案        |
| 7/2  | 选7个  | 全选6个 | 10     | ⭐⭐⭐   | 风险较高，需要精准        |
| 5/2  | 选5个  | 全选6个 | 1      | ⭐⭐⭐⭐⭐ | 风险最高，只有1注，最精准 |

#### 算法细节
1. **特征生成**：基于历史开奖和规则匹配生成特征向量
2. **概率预测**：使用LightGBM模型预测每个号码的出现概率
3. **号码排序**：按概率从高到低排序
4. **档位生成**：选取前N个高概率号码组成档位
5. **注单生成**：根据概率和号码组合生成具体注单
6. **证据链生成**：为每个号码标注匹配的规则和置信度
7. **Bandit推荐**：使用Thompson Sampling根据历史奖励推荐最优档位

#### 注意事项
- 前区和后区使用独立的模型
- 后区通常使用固定的6个号码（大乐透规则）
- 某些档位可能无法生成足够的注单（少于指定数量）
- 证据链支持多级：A级高度可信，B级中等，C级低
- 模型版本为 `v{n}_{area}_{train_end_issue}` 格式
- Thompson Sampling根据Beta分布采样，支持利用-探索均衡

---

## 查询接口

### 6. 查询开奖结果

#### 接口信息
- **端点**: `GET /draw/{game_code}/{issue}`
- **描述**: 查询指定期号的开奖号码
- **认证**: 无

#### 路径参数
| 参数      | 类型   | 必需 | 说明     | 示例      |
| --------- | ------ | ---- | -------- | --------- |
| game_code | string | ✓    | 游戏代码 | `dlt`     |
| issue     | string | ✓    | 期号     | `2026006` |

#### 请求示例
```bash
curl http://127.0.0.1:8000/draw/dlt/2026006
```

#### 响应示例 - 成功
```json
{
  "ok": true,
  "game_code": "dlt",
  "issue": "2026006",
  "draw_date": "2026-01-14",
  "front": [3, 7, 15, 22, 28, 35],
  "back": [5, 12]
}
```

#### 响应示例 - 失败
```json
{
  "ok": false,
  "error": "not found"
}
```

#### 响应说明
| 字段      | 类型    | 说明         |
| --------- | ------- | ------------ |
| ok        | boolean | 查询是否成功 |
| game_code | string  | 游戏代码     |
| issue     | string  | 期号         |
| draw_date | date    | 开奖日期     |
| front     | array   | 前区号码     |
| back      | array   | 后区号码     |

---

### 7. 查询作者预测

#### 接口信息
- **端点**: `GET /authors/{game_code}/{issue}`
- **描述**: 查询某期的所有作者预测
- **认证**: 无

#### 路径参数
| 参数      | 类型   | 必需 | 说明     | 示例      |
| --------- | ------ | ---- | -------- | --------- |
| game_code | string | ✓    | 游戏代码 | `dlt`     |
| issue     | string | ✓    | 期号     | `2026007` |

#### 请求示例
```bash
curl http://127.0.0.1:8000/authors/dlt/2026007
```

#### 响应示例
```json
{
  "ok": true,
  "count": 5,
  "items": [
    {
      "author": "author_001",
      "source": "site17500",
      "front_pool": [1, 5, 8, 12, 15, 22, 28, 32, 35],
      "back_pool": [1, 3, 5, 8, 12],
      "url": "http://example.com/article/12345",
      "title": "2026007期大乐透预测分析"
    },
    {
      "author": "author_002",
      "source": "site17500",
      "front_pool": [3, 7, 12, 18, 25, 30, 35],
      "back_pool": [2, 5, 8],
      "url": "http://example.com/article/12346",
      "title": "大乐透2026007期走势分析"
    }
  ]
}
```

#### 响应说明
| 字段  | 类型    | 说明         |
| ----- | ------- | ------------ |
| ok    | boolean | 查询是否成功 |
| count | int     | 预测数量     |
| items | array   | 预测详情数组 |

**items数组元素**：
| 字段       | 类型   | 说明         |
| ---------- | ------ | ------------ |
| author     | string | 作者代码     |
| source     | string | 数据来源     |
| front_pool | array  | 前区候选号码 |
| back_pool  | array  | 后区候选号码 |
| url        | string | 原始文章链接 |
| title      | string | 文章标题     |

---

### 8. 查询AI预测

#### 接口信息
- **端点**: `GET /ai/{game_code}/{issue}`
- **描述**: 查询某期的AI预测结果（所有档位）
- **认证**: 无

#### 路径参数
| 参数      | 类型   | 必需 | 说明     | 示例      |
| --------- | ------ | ---- | -------- | --------- |
| game_code | string | ✓    | 游戏代码 | `dlt`     |
| issue     | string | ✓    | 期号     | `2026007` |

#### 请求示例
```bash
curl http://127.0.0.1:8000/ai/dlt/2026007
```

#### 响应示例
```json
{
  "ok": true,
  "count": 4,
  "items": [
    {
      "tier": "15/6",
      "arm": "strategy_001",
      "recommended": false,
      "front_pool": [1, 3, 5, 7, 8, 12, 15, 18, 22, 25, 28, 32, 35, 36, 43],
      "back_pool": [1, 3, 5, 6, 8, 12],
      "tickets": [
        ["1", "3", "5", "7", "8", "12", "1", "3"],
        ["1", "3", "5", "7", "8", "12", "1", "5"]
      ],
      "evidence": {
        "1": {
          "rules": [
            {
              "rule_code": "HIT",
              "level": "A",
              "weight": 0.85
            }
          ],
          "confidence": 0.87
        }
      }
    },
    {
      "tier": "10/4",
      "arm": "strategy_002",
      "recommended": true,
      "front_pool": [1, 5, 8, 12, 15, 22, 28, 32, 35, 43],
      "back_pool": [1, 3, 5, 6, 8, 12],
      "tickets": [
        ["1", "5", "8", "12", "15", "22", "1", "3"]
      ],
      "evidence": {}
    },
    {
      "tier": "7/2",
      "arm": "strategy_003",
      "recommended": false,
      "front_pool": [1, 5, 8, 15, 22, 35, 43],
      "back_pool": [1, 3, 5, 6, 8, 12],
      "tickets": [],
      "evidence": {}
    },
    {
      "tier": "5/2",
      "arm": "strategy_004",
      "recommended": false,
      "front_pool": [1, 8, 15, 22, 35],
      "back_pool": [1, 3, 5, 6, 8, 12],
      "tickets": [
        ["1", "8", "15", "22", "35", "1", "3"]
      ],
      "evidence": {}
    }
  ]
}
```

#### 响应说明
| 字段  | 类型    | 说明         |
| ----- | ------- | ------------ |
| ok    | boolean | 查询是否成功 |
| count | int     | AI预测数量   |
| items | array   | 预测详情数组 |

**items数组元素**：
| 字段        | 类型    | 说明           |
| ----------- | ------- | -------------- |
| tier        | string  | 档位代码       |
| arm         | string  | 策略代码       |
| recommended | boolean | 是否为推荐方案 |
| front_pool  | array   | 前区号码池     |
| back_pool   | array   | 后区号码池     |
| tickets     | array   | 具体注单       |
| evidence    | object  | 证据链         |

---

## 错误处理

### 通用错误响应格式
```json
{
  "ok": false,
  "error": "Error message",
  "detail": "More detailed error information"
}
```

### 常见错误码

| 错误                          | 状态码 | 说明         | 处理建议                     |
| ----------------------------- | ------ | ------------ | ---------------------------- |
| not found                     | 200    | 资源不存在   | 检查期号或游戏代码是否正确   |
| Network error                 | 200    | 爬虫网络错误 | 检查网络连接，稍后重试       |
| parsing failed                | 200    | 页面解析失败 | 目标网站可能变更，需更新爬虫 |
| Issue not found               | 200    | 期号不存在   | 等待期号开奖或检查期号       |
| Not enough author predictions | 200    | 作者预测不足 | 需要更多作者预测才能预测     |
| No trained model              | 200    | 模型未训练   | 等待模型训练完成（自动触发） |
| Only dlt supported            | 200    | 仅支持大乐透 | 其他彩种需扩展开发           |

### 错误恢复策略

1. **网络错误**：自动重试（指数退避）
2. **解析失败**：记录错误日志，通知管理员更新爬虫
3. **数据不足**：等待更多数据或调整规则
4. **模型问题**：自动触发重新训练

---

## 数据约束

### 号码范围
| 游戏          | 前区范围 | 后区范围 |
| ------------- | -------- | -------- |
| dlt（大乐透） | 1-35     | 1-12     |

### 档位规则
- **15/6**: 选15个前区 + 全选6个后区
- **10/4**: 选10个前区 + 全选6个后区
- **7/2**: 选7个前区 + 全选6个后区
- **5/2**: 选5个前区 + 全选6个后区

### 数据有效性检查
- 号码范围检查
- 去重处理
- 日期格式验证
- 期号格式验证

---

## 性能指标

| 接口                | 平均响应时间 | 最大响应时间 | 备注             |
| ------------------- | ------------ | ------------ | ---------------- |
| /health             | 10ms         | 50ms         | -                |
| POST /crawl/draws   | 3-10s        | 30s          | 取决于网络       |
| POST /crawl/authors | 5-30s        | 60s          | 取决于爬虫数据量 |
| POST /analyze       | 1-3s         | 10s          | 取决于数据量     |
| POST /predict       | 2-5s         | 15s          | 包括模型推理时间 |
| GET /draw           | 50ms         | 200ms        | -                |
| GET /authors        | 100ms        | 500ms        | 取决于数据量     |
| GET /ai             | 100ms        | 500ms        | 取决于数据量     |

---

## 使用示例

### 完整工作流

#### 1. 爬取最新数据
```bash
# 爬取开奖结果
curl -X POST http://127.0.0.1:8000/crawl/draws/dlt
# 等待响应，记录最新期号（如 2026006）

# 爬取作者预测（下一期）
curl -X POST http://127.0.0.1:8000/crawl/authors/dlt
# 等待响应
```

#### 2. 分析已开奖期号
```bash
# 分析期号 2026006（已开奖）
curl -X POST http://127.0.0.1:8000/analyze/dlt/2026006
# 更新规则权重和作者评分
```

#### 3. 预测下一期
```bash
# 预测期号 2026007（未开奖）
curl -X POST http://127.0.0.1:8000/predict/dlt/2026007

# 查看预测详情（包含推荐档位）
curl http://127.0.0.1:8000/ai/dlt/2026007
```

#### 4. 持续优化
```bash
# 期号 2026007 开奖后
curl -X POST http://127.0.0.1:8000/analyze/dlt/2026007
# 系统自动更新规则权重，下次预测会更优
```

### Python 使用示例

```python
import httpx

base_url = "http://127.0.0.1:8000"

async def crawl_and_predict():
    async with httpx.AsyncClient() as client:
        # 爬取数据
        draws = await client.post(f"{base_url}/crawl/draws/dlt")
        authors = await client.post(f"{base_url}/crawl/authors/dlt")
        
        # 分析已开奖期号
        analyze = await client.post(f"{base_url}/analyze/dlt/2026006")
        
        # 预测下期
        predict = await client.post(f"{base_url}/predict/dlt/2026007")
        
        result = predict.json()
        if result['ok']:
            recommendation = result['recommendation']
            print(f"推荐档位: {recommendation['recommended_tier']}")
            print(f"推荐策略: {recommendation['recommended_arm']}")
```

---

## 限制和注意事项

### API限制
- 无请求速率限制（可添加）
- 无身份验证（可添加）
- 无请求大小限制

### 数据限制
- 爬虫可能因网站变更而失效
- 历史数据用于训练模型，越多越好
- 特定日期可能没有开奖（休市）

### 运维建议
1. 定期备份数据库
2. 监控爬虫错误率
3. 定期评估模型性能
4. 检查Bandit算法的收敛性
5. 定期更新规则定义

---

## API 版本
- 当前版本: v1.0
- 发布日期: 2026-01-14
- 更新日期: 持续更新中

