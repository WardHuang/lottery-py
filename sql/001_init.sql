CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS sys_param (
  id            BIGSERIAL PRIMARY KEY,
  namespace     TEXT NOT NULL,
  scope         TEXT NOT NULL,
  key           TEXT NOT NULL,
  value_json    JSONB NOT NULL,
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(namespace, scope, key)
);

CREATE TABLE IF NOT EXISTS draw_result (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  issue         TEXT NOT NULL,
  draw_date     DATE NULL,
  front_nums    INT[] NOT NULL,
  back_nums     INT[] NOT NULL,
  raw_json      JSONB NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(game_code, issue)
);

CREATE TABLE IF NOT EXISTS author_prediction (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  issue         TEXT NOT NULL,
  author_code   TEXT NOT NULL,
  source        TEXT NOT NULL,
  article_url   TEXT NULL,
  title         TEXT NULL,
  published_at  TIMESTAMPTZ NULL,
  front_pool    INT[] NOT NULL,
  back_pool     INT[] NOT NULL,
  raw_text      TEXT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(game_code, issue, author_code, source)
);

CREATE TABLE IF NOT EXISTS eval_author (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  issue         TEXT NOT NULL,
  author_code   TEXT NOT NULL,
  hit_front     INT NOT NULL,
  hit_back      INT NOT NULL,
  near_front    INT NOT NULL,
  near_back     INT NOT NULL,
  detail_json   JSONB NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(game_code, issue, author_code)
);

CREATE TABLE IF NOT EXISTS rule_definition (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  rule_code     TEXT NOT NULL,
  level         TEXT NOT NULL,
  description   TEXT NOT NULL,
  params_json   JSONB NOT NULL DEFAULT '{}'::jsonb,
  enabled       BOOLEAN NOT NULL DEFAULT TRUE,
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(game_code, rule_code)
);

CREATE TABLE IF NOT EXISTS rule_stat (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  author_code   TEXT NULL,
  rule_code     TEXT NOT NULL,
  support       DOUBLE PRECISION NOT NULL DEFAULT 0,
  success       DOUBLE PRECISION NOT NULL DEFAULT 0,
  weight        DOUBLE PRECISION NOT NULL DEFAULT 0,
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(game_code, author_code, rule_code)
);

CREATE TABLE IF NOT EXISTS rule_match (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  issue         TEXT NOT NULL,
  target_type   TEXT NOT NULL,
  target_key    TEXT NOT NULL,
  matched_rules JSONB NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS model_run (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  area          TEXT NOT NULL,
  version       TEXT NOT NULL,
  train_end_issue TEXT NULL,
  params_json   JSONB NOT NULL,
  metrics_json  JSONB NOT NULL,
  model_path    TEXT NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS bandit_arm_stat (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  tier_code     TEXT NOT NULL,
  arm_code      TEXT NOT NULL,
  alpha         DOUBLE PRECISION NOT NULL DEFAULT 1.0,
  beta          DOUBLE PRECISION NOT NULL DEFAULT 1.0,
  pulls         BIGINT NOT NULL DEFAULT 0,
  reward_sum    DOUBLE PRECISION NOT NULL DEFAULT 0,
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(game_code, tier_code, arm_code)
);

CREATE TABLE IF NOT EXISTS ai_prediction (
  id            BIGSERIAL PRIMARY KEY,
  game_code     TEXT NOT NULL,
  issue         TEXT NOT NULL,
  tier_code     TEXT NOT NULL,
  arm_code      TEXT NOT NULL,
  front_pool    INT[] NOT NULL,
  back_pool     INT[] NOT NULL,
  tickets_json  JSONB NOT NULL,
  evidence_json JSONB NOT NULL,
  recommended   BOOLEAN NOT NULL DEFAULT FALSE,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_draw_game_issue ON draw_result(game_code, issue);
CREATE INDEX IF NOT EXISTS idx_pred_game_issue ON author_prediction(game_code, issue);
CREATE INDEX IF NOT EXISTS idx_eval_game_issue ON eval_author(game_code, issue);
CREATE INDEX IF NOT EXISTS idx_ai_game_issue ON ai_prediction(game_code, issue);

-- seed rule definitions (dlt)
INSERT INTO rule_definition(game_code, rule_code, level, description, params_json, enabled) VALUES
('dlt','HIT','A','作者号池直接包含该号码','{}'::jsonb,TRUE),
('dlt','CONSENSUS','A','多作者一致包含该号码（>=2）','{"min_authors":2}'::jsonb,TRUE),
('dlt','NEAR','B','相邻号规律：作者号池包含 n±1','{"delta":1}'::jsonb,TRUE),
('dlt','BETWEEN','B','夹心号规律：作者号池包含 n-1 与 n+1','{}'::jsonb,TRUE),
('dlt','STAT_PROB','C','历史统计/模型概率兜底（概率高）','{}'::jsonb,TRUE)
ON CONFLICT DO NOTHING;

-- seed params
INSERT INTO sys_param(namespace, scope, key, value_json) VALUES
('game','dlt','definition','{"front_range":[1,35],"back_range":[1,12],"front_pick":5,"back_pick":2,"name":"超级大乐透"}'::jsonb),
('game','ssq','definition','{"front_range":[1,33],"back_range":[1,16],"front_pick":6,"back_pick":1,"name":"双色球"}'::jsonb),
('source','cwl','endpoint','{"url":"http://www.cwl.gov.cn/cwl_admin/front/cwlkj/search/kjxx/findDrawNotice"}'::jsonb),
('source','sporttery','endpoint','{"url":"https://webapi.sporttery.cn/gateway/lottery/getHistoryPageListV1.qry"}'::jsonb),
('game','dlt','sporttery_mapping','{"gameNo":"85","provinceId":0,"isVerify":1}'::jsonb),
('game','ssq','cwl_mapping','{"name":"ssq"}'::jsonb),
('parser','dlt','extract','{"front_pool_size_range":[10,20],"back_pool_size_range":[2,6],"issue_regex":"(\\d{5,7})期","number_regex":"\\b\\d{1,2}\\b"}'::jsonb),
('author_source','17500','dlt_lists','{"source":"17500","game_code":"dlt","list_urls":["https://www.17500.cn/arts/alist-108-1.html","https://www.17500.cn/arts/alist-99-1.html","https://www.17500.cn/arts/alist-705-1.html"],"author_codes":[{"list_id":"108","author_code":"A108"},{"list_id":"99","author_code":"A099"},{"list_id":"705","author_code":"A705"}],"list_link_selector":"div.navbox a","detail_selector":"div.show_box"}'::jsonb),
('predictor','dlt','tiers','{"tiers":[{"code":"T15_6","front_topn":15,"back_topn":6,"ticket_count":10},{"code":"T10_4","front_topn":10,"back_topn":4,"ticket_count":10},{"code":"T7_2","front_topn":7,"back_topn":2,"ticket_count":10},{"code":"T5_2","front_topn":5,"back_topn":2,"ticket_count":1}],"ticket_seed_mode":"issue"}'::jsonb),
('reward','dlt','formula','{"hit_front":1.0,"hit_back":2.0,"near_front":0.2,"near_back":0.4}'::jsonb),
('rules','dlt','weighting','{"alpha":1.0,"beta":3.0,"decay":0.98}'::jsonb),
('ml','dlt','lgbm_params','{"n_estimators":400,"learning_rate":0.05,"num_leaves":31,"min_child_samples":30,"subsample":0.9,"colsample_bytree":0.9,"reg_lambda":1.0,"random_state":42}'::jsonb),
('bandit','dlt','arms','{"arms":[{"code":"GREEDY","desc":"概率优先 + 轻度分散"},{"code":"DIVERSE","desc":"强分散覆盖（区间/奇偶）"},{"code":"CONSENSUS","desc":"作者共识加成"},{"code":"NEARBOOST","desc":"相邻号增强"}]}'::jsonb)
ON CONFLICT DO NOTHING;
