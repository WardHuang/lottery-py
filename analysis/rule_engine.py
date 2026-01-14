from __future__ import annotations

import math
from sqlalchemy.orm import Session
from infra import repos
from infra.param_store import require_param


def _logit(p: float) -> float:
    p = max(1e-6, min(1 - 1e-6, p))
    return math.log(p / (1 - p))


def update_rule_weights_from_issue(db: Session, game_code: str, issue: str):
    """Update rule_stat based on eval_author for this issue (approximation).

    HIT: support += pool_size, success += hits
    NEAR: support += pool_size, success += near_hits
    BETWEEN: support += pool_size, success += between_hits (from detail)
    CONSENSUS: global (author_code NULL): support += count(consensus candidates), success += consensus_hits
    """
    cfg = require_param(db, "rules", game_code, "weighting")
    alpha = float(cfg.get("alpha", 1.0))
    beta = float(cfg.get("beta", 3.0))
    decay = float(cfg.get("decay", 0.98))

    evals = repos.list_eval_authors(db, game_code, issue)
    if not evals:
        return

    # consensus candidates based on author pools
    preds = repos.list_author_preds(db, game_code, issue)
    author_front_pools = [set(p.front_pool) for p in preds]
    author_back_pools = [set(p.back_pool) for p in preds]

    def consensus_candidates(pools, min_authors=2):
        from collections import Counter
        c = Counter()
        for s in pools:
            c.update(list(s))
        return [n for n, cnt in c.items() if cnt >= min_authors], c

    front_cons, front_cnt = consensus_candidates(author_front_pools, 2)
    back_cons, back_cnt = consensus_candidates(author_back_pools, 2)

    draw = repos.get_draw(db, game_code, issue)
    if draw is None:
        return
    front_draw = list(draw.front_nums)
    back_draw = list(draw.back_nums)
    front_cons_hit = sum(1 for n in front_draw if n in set(front_cons))
    back_cons_hit = sum(1 for n in back_draw if n in set(back_cons))

    # helper to decay old values
    def decay_row(author_code: str | None, rule_code: str):
        row = repos.get_rule_stat(db, game_code, author_code, rule_code)
        if row is None:
            return 0.0, 0.0
        return row.support * decay, row.success * decay

    # update per author
    for ev in evals:
        author = ev.author_code

        # HIT
        s0, c0 = decay_row(author, "HIT")
        # support counts suggested numbers (front+back)
        pred = next((p for p in preds if p.author_code == author), None)
        if pred is None:
            continue
        support_add = len(pred.front_pool) + len(pred.back_pool)
        success_add = ev.hit_front + ev.hit_back
        s = s0 + support_add
        c = c0 + success_add
        p = (c + alpha) / (s + alpha + beta)
        w = _logit(p)
        repos.upsert_rule_stat(db, game_code, author, "HIT", s, c, w)

        # NEAR
        s0, c0 = decay_row(author, "NEAR")
        support_add = len(pred.front_pool) + len(pred.back_pool)
        success_add = ev.near_front + ev.near_back
        s = s0 + support_add
        c = c0 + success_add
        p = (c + alpha) / (s + alpha + beta)
        w = _logit(p)
        repos.upsert_rule_stat(db, game_code, author, "NEAR", s, c, w)

        # BETWEEN (use detail between_front/back)
        s0, c0 = decay_row(author, "BETWEEN")
        between_front = int(ev.detail_json.get("between_front", 0))
        between_back = int(ev.detail_json.get("between_back", 0))
        support_add = len(pred.front_pool) + len(pred.back_pool)
        success_add = between_front + between_back
        s = s0 + support_add
        c = c0 + success_add
        p = (c + alpha) / (s + alpha + beta)
        w = _logit(p)
        repos.upsert_rule_stat(db, game_code, author, "BETWEEN", s, c, w)

    # global consensus
    s0, c0 = decay_row(None, "CONSENSUS")
    support_add = len(front_cons) + len(back_cons)
    success_add = front_cons_hit + back_cons_hit
    s = s0 + support_add
    c = c0 + success_add
    p = (c + alpha) / (s + alpha + beta)
    w = _logit(p)
    repos.upsert_rule_stat(db, game_code, None, "CONSENSUS", s, c, w)

    repos.commit(db)
