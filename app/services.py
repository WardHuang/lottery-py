from __future__ import annotations

import time
from collections import Counter
from sqlalchemy.orm import Session

from infra.param_store import require_param
from infra import repos

from collector.draws.sporttery import fetch_sporttery_history, normalize_item
from collector.draws.cwl import fetch_cwl_history, normalize_item_ssq
from collector.authors.site17500 import crawl_17500_list, crawl_17500_detail, extract_dlt_prediction_from_17500

from analysis.evaluator import eval_author_against_draw
from analysis.rule_engine import update_rule_weights_from_issue

from ml.lgbm_trainer import train_lgbm
from ml.lgbm_predictor import predict_probs

from bandit.policy import pick_recommended
from bandit.arms import apply_arm_adjustments
from predictor.ticket_optimizer import generate_tickets
from predictor.explain import build_number_evidence


def _issue_key(issue: str):
    try:
        return int(issue)
    except Exception:
        return issue


async def crawl_draws(db: Session, game_code: str, page_size: int = 30, mode: str = "incremental", limit: int = 30):
    """
    爬取开奖结果

    支持两种模式：
    - incremental: 增量爬取（从最后一期开始向前爬）
    - full: 全量爬取（爬取指定数量的最新数据）

    Args:
        db: 数据库session
        game_code: 游戏代码 ('dlt' 或 'ssq')
        page_size: 单页爬取数量 (默认30)
        mode: 爬取模式 ('incremental'增量 / 'full'全量)
        limit: 爬取数量限制 (默认30期)

    Returns:
        {'ok': bool, 'count': int, 'mode': str, 'error': str (可选)}
    """
    import logging
    logger = logging.getLogger(__name__)

    try:
        # 检查模式有效性
        if mode not in ["incremental", "full"]:
            return {"ok": False, "error": f"无效的模式: {mode}，应为 'incremental' 或 'full'"}

        logger.info(f"[爬虫] 开始爬取 {game_code} ({mode}模式，最多{limit}期)...")

        if game_code == "dlt":
            try:
                endpoint = require_param(
                    db, "source", "sporttery", "endpoint")["url"]
                mapping = require_param(db, "game", "dlt", "sporttery_mapping")
            except Exception as e:
                logger.error(f"[爬虫] 读取配置参数失败: {str(e)}")
                return {"ok": False, "error": f"配置参数读取失败: {str(e)}"}

            try:
                # 增量模式：只爬取新数据
                if mode == "incremental":
                    latest_draw = repos.get_latest_draw(db, game_code)
                    if latest_draw:
                        logger.info(
                            f"[爬虫] 增量模式：最后一期为 {latest_draw.issue}，将爬取新数据...")
                    else:
                        logger.info(f"[爬虫] 增量模式：数据库为空，将爬取最新 {limit} 期...")
                        limit = min(limit, page_size)

                # 全量模式：爬取指定数量
                effective_limit = limit if mode == "full" else min(
                    limit, page_size)

                items = await fetch_sporttery_history(
                    endpoint,
                    mapping,
                    page_size=page_size,
                    page_no=1,
                    term_limits=effective_limit,
                    max_retries=3,
                    timeout=30
                )
            except Exception as e:
                logger.error(f"[爬虫] 爬取失败: {str(e)}")
                return {"ok": False, "error": f"爬取失败: {str(e)}", "mode": mode}

            # 处理爬取的数据
            count = 0
            skipped = 0
            errors = []

            for it in items:
                try:
                    issue, draw_date, front, back, raw = normalize_item(
                        game_code, it)
                    if not issue or len(front) == 0:
                        logger.debug(f"[爬虫] 跳过无效数据: {it}")
                        skipped += 1
                        continue

                    # 增量模式：检查是否已存在
                    if mode == "incremental":
                        existing = repos.get_draw(db, game_code, issue)
                        if existing:
                            logger.debug(f"[爬虫] 期号 {issue} 已存在，跳过")
                            skipped += 1
                            continue

                    repos.upsert_draw(db, game_code, issue,
                                      draw_date, front, back, raw)
                    count += 1
                    logger.debug(f"[爬虫] 已保存期号 {issue}: 前{front} 后{back}")

                except Exception as e:
                    error_msg = f"处理数据失败: {str(e)}"
                    logger.warning(f"[爬虫] {error_msg}")
                    errors.append(error_msg)

            logger.info(
                f"[爬虫] {mode}模式完成：新增{count}条，跳过{skipped}条，错误{len(errors)}条")
            result = {"ok": True, "count": count,
                      "skipped": skipped, "mode": mode}
            if errors:
                result["warnings"] = errors[:5]  # 只返回前5个错误
            return result

        # 双色球
        elif game_code == "ssq":
            logger.info(f"[爬虫] 开始爬取 {game_code} ({mode}模式，最多{limit}期)...")

            try:
                endpoint = require_param(
                    db, "source", "cwl", "endpoint")["url"]
                name = require_param(db, "game", "ssq", "cwl_mapping")["name"]
            except Exception as e:
                logger.error(f"[爬虫] 读取配置参数失败: {str(e)}")
                return {"ok": False, "error": f"配置参数读取失败: {str(e)}", "mode": mode}

            try:
                effective_limit = limit if mode == "full" else min(
                    limit, page_size)

                data = await fetch_cwl_history(
                    endpoint,
                    name=name,
                    page_no=1,
                    page_size=page_size,
                    issue_count=effective_limit
                )
            except Exception as e:
                logger.error(f"[爬虫] 爬取失败: {str(e)}")
                return {"ok": False, "error": f"爬取失败: {str(e)}", "mode": mode}

            results = (data.get("result") or {}).get(
                "result") or data.get("result") or []
            count = 0
            skipped = 0
            errors = []

            for it in results:
                try:
                    issue, draw_date, front, back, raw = normalize_item_ssq(it)
                    if not issue or not front:
                        logger.debug(f"[爬虫] 跳过无效数据: {it}")
                        skipped += 1
                        continue

                    # 增量模式：检查是否已存在
                    if mode == "incremental":
                        existing = repos.get_draw(db, game_code, issue)
                        if existing:
                            logger.debug(f"[爬虫] 期号 {issue} 已存在，跳过")
                            skipped += 1
                            continue

                    repos.upsert_draw(db, game_code, issue,
                                      draw_date, front, back, raw)
                    count += 1
                    logger.debug(f"[爬虫] 已保存期号 {issue}: 前{front} 后{back}")

                except Exception as e:
                    error_msg = f"处理数据失败: {str(e)}"
                    logger.warning(f"[爬虫] {error_msg}")
                    errors.append(error_msg)

            logger.info(
                f"[爬虫] {mode}模式完成：新增{count}条，跳过{skipped}条，错误{len(errors)}条")
            result = {"ok": True, "count": count,
                      "skipped": skipped, "mode": mode}
            if errors:
                result["warnings"] = errors[:5]  # 只返回前5个错误
            return result

        else:
            error_msg = f"不支持的游戏代码: {game_code}"
            logger.error(f"[爬虫] {error_msg}")
            return {"ok": False, "error": error_msg}

    except Exception as e:
        logger.exception(f"[爬虫] 未预期的错误: {str(e)}")
        return {"ok": False, "error": f"系统错误: {str(e)}"}


async def crawl_authors_17500_dlt(db: Session):
    cfg = require_param(db, "author_source", "17500", "dlt_lists")
    parser_cfg = require_param(db, "parser", "dlt", "extract")
    game_def = require_param(db, "game", "dlt", "definition")

    list_urls = cfg["list_urls"]
    link_selector = cfg.get("list_link_selector", "div.navbox a")
    detail_selector = cfg.get("detail_selector", "div.show_box")

    list_id_to_author = {a["list_id"]: a["author_code"]
                         for a in cfg.get("author_codes", [])}

    inserted = 0
    scanned = 0
    for list_url in list_urls:
        scanned += 1
        # infer author_code by list id
        m = None
        # list_url like ...alist-108-1.html
        import re
        mm = re.search(r"alist-(\d+)-", list_url)
        if mm:
            m = mm.group(1)
        author_code = list_id_to_author.get(m, f"A{m}" if m else "UNKNOWN")

        links = await crawl_17500_list(list_url, link_selector)
        # only process a limited number of latest links to avoid heavy load
        for u in links[:15]:
            title, text, _ = await crawl_17500_detail(u, detail_selector)
            rec = await extract_dlt_prediction_from_17500(u, title, text, parser_cfg, game_def)
            if not rec:
                continue
            repos.upsert_author_pred(
                db, "dlt", rec["issue"], author_code, "17500",
                rec["front_pool"], rec["back_pool"],
                article_url=rec.get("article_url"), title=rec.get("title"),
                raw_text=rec.get("raw_text")
            )
            inserted += 1

    return {"ok": True, "scanned_lists": scanned, "upserts": inserted}


def analyze_issue(db: Session, game_code: str, issue: str):
    dr = repos.get_draw(db, game_code, issue)
    if dr is None:
        raise ValueError(f"draw_result not found for {game_code}/{issue}")
    preds = repos.list_author_preds(db, game_code, issue)
    if not preds:
        raise ValueError(
            f"author_prediction not found for {game_code}/{issue}")

    front_draw = list(dr.front_nums)
    back_draw = list(dr.back_nums)

    # per-author eval
    for p in preds:
        ev = eval_author_against_draw(
            front_draw, back_draw, p.front_pool, p.back_pool)
        repos.upsert_eval_author(db, game_code, issue, p.author_code,
                                 ev.hit_front, ev.hit_back, ev.near_front, ev.near_back, ev.detail)

    # update rule weights
    update_rule_weights_from_issue(db, game_code, issue)

    # update bandit feedback if there are predictions for this issue
    _update_bandit_from_ai_predictions(db, game_code, issue)

    return {"ok": True, "authors": [p.author_code for p in preds], "front_draw": front_draw, "back_draw": back_draw}


def _ticket_reward(ticket: dict, front_draw: list[int], back_draw: list[int], reward_cfg: dict) -> float:
    hit_f = sum(1 for n in front_draw if n in set(ticket["front"]))
    hit_b = sum(1 for n in back_draw if n in set(ticket["back"]))

    # near: drawn number is adjacent to ticket number (and not necessarily hit)
    tf = set(ticket["front"])
    tb = set(ticket["back"])
    near_f = sum(1 for n in front_draw if (n-1) in tf or (n+1) in tf)
    near_b = sum(1 for n in back_draw if (n-1) in tb or (n+1) in tb)

    return (reward_cfg["hit_front"]*hit_f + reward_cfg["hit_back"]*hit_b +
            reward_cfg.get("near_front", 0.0)*near_f + reward_cfg.get("near_back", 0.0)*near_b)


def _update_bandit_from_ai_predictions(db: Session, game_code: str, issue: str):
    dr = repos.get_draw(db, game_code, issue)
    if dr is None:
        return
    reward_cfg = require_param(db, "reward", game_code, "formula")
    max_reward = (5*reward_cfg["hit_front"] + 2*reward_cfg["hit_back"] +
                  5*reward_cfg.get("near_front", 0.0) + 2*reward_cfg.get("near_back", 0.0))

    preds = repos.list_ai_predictions(db, game_code, issue)
    if not preds:
        return

    for ap in preds:
        tickets = ap.tickets_json.get("tickets", [])
        if not tickets:
            continue
        best = max(_ticket_reward(t, list(dr.front_nums), list(
            dr.back_nums), reward_cfg) for t in tickets)
        norm = max(0.0, min(1.0, best / max_reward))

        row = repos.get_or_create_bandit(
            db, game_code, ap.tier_code, ap.arm_code)
        # fractional update for Beta
        row.alpha += norm
        row.beta += (1.0 - norm)
        row.pulls += 1
        row.reward_sum += best
        repos.update_bandit(db, row)


def _rank_candidates_for_area(db: Session, game_code: str, issue: str, area: str, probs: dict[int, float], arm_code: str):
    # compute author pools and counts
    preds = repos.list_author_preds(db, game_code, issue)
    author_pools = {}
    for p in preds:
        author_pools[p.author_code] = set(
            p.front_pool if area == "front" else p.back_pool)

    cnt_in = Counter()
    cnt_near = Counter()
    cnt_between = Counter()

    for a, pool in author_pools.items():
        for n in pool:
            cnt_in[n] += 1
        for n in range(min(probs.keys()), max(probs.keys())+1):
            if (n-1) in pool or (n+1) in pool:
                cnt_near[n] += 1
            if (n-1) in pool and (n+1) in pool:
                cnt_between[n] += 1

    # consensus_cnt = cnt_in[n]
    scored = []
    for n, p in probs.items():
        score = apply_arm_adjustments(
            arm_code=arm_code,
            area=area,
            num=n,
            base_prob=p,
            author_include_cnt=int(cnt_in.get(n, 0)),
            author_near_cnt=int(cnt_near.get(n, 0)),
            author_between_cnt=int(cnt_between.get(n, 0)),
            consensus_cnt=int(cnt_in.get(n, 0)),
        )
        scored.append((n, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored, author_pools, cnt_in


def _ensure_models(db: Session, game_code: str):
    # train if missing
    if repos.latest_model_run(db, game_code, "front") is None:
        train_lgbm(db, game_code, "front")
    if repos.latest_model_run(db, game_code, "back") is None:
        train_lgbm(db, game_code, "back")


def predict_issue(db: Session, game_code: str, issue: str):
    if game_code != "dlt":
        raise ValueError(
            "This code package focuses on dlt for now. Extend via sys_param + source modules.")

    # Make sure we have some author predictions; allow empty but warn in response
    author_preds = repos.list_author_preds(db, game_code, issue)

    _ensure_models(db, game_code)

    probs_front = predict_probs(db, game_code, issue, "front")
    probs_back = predict_probs(db, game_code, issue, "back")

    tiers_cfg = require_param(db, "predictor", game_code, "tiers")
    tiers = tiers_cfg["tiers"]
    arms_cfg = require_param(db, "bandit", game_code, "arms")["arms"]
    arm_codes = [a["code"] for a in arms_cfg]

    # get bandit stats for recommendation
    stat_rows = []
    for t in tiers:
        for arm in arm_codes:
            row = repos.get_or_create_bandit(db, game_code, t["code"], arm)
            stat_rows.append(
                (t["code"], arm, float(row.alpha), float(row.beta)))
    rec = pick_recommended(stat_rows)

    # clear existing predictions for this issue
    repos.clear_ai_predictions(db, game_code, issue)

    # produce outputs for all (tier, arm)
    responses = []
    for t in tiers:
        tier_code = t["code"]
        for arm in arm_codes:
            # rank candidates for this arm
            front_scored, author_pools_front, cnt_in_front = _rank_candidates_for_area(
                db, game_code, issue, "front", probs_front, arm)
            back_scored, author_pools_back, cnt_in_back = _rank_candidates_for_area(
                db, game_code, issue, "back", probs_back, arm)

            front_pool = sorted([n for n, _ in front_scored[:t["front_topn"]]])
            back_pool = sorted([n for n, _ in back_scored[:t["back_topn"]]])

            # evidence map for pool numbers
            evidence = {"front": {}, "back": {}}
            for n in front_pool:
                consensus_cnt = int(cnt_in_front.get(n, 0))
                evidence["front"][str(n)] = build_number_evidence(
                    db, game_code, issue, "front", n, probs_front.get(n, 0.0), author_pools_front, consensus_cnt)
            for n in back_pool:
                consensus_cnt = int(cnt_in_back.get(n, 0))
                evidence["back"][str(n)] = build_number_evidence(
                    db, game_code, issue, "back", n, probs_back.get(n, 0.0), author_pools_back, consensus_cnt)

            # ticket generation
            seed = int(issue) if str(issue).isdigit() else int(time.time())
            mode = "DIVERSE" if arm == "DIVERSE" else "GREEDY"
            tickets = generate_tickets(front_pool, back_pool, probs_front, probs_back, int(
                t["ticket_count"]), seed=seed, mode=mode)

            tickets_json = {"tickets": tickets}
            is_rec = (tier_code == rec.tier_code and arm == rec.arm_code)
            repos.insert_ai_prediction(
                db, game_code, issue, tier_code, arm, front_pool, back_pool, tickets_json, evidence, is_rec)

            responses.append({
                "tier": tier_code,
                "arm": arm,
                "front_pool": front_pool,
                "back_pool": back_pool,
                "tickets": tickets,
                "recommended": is_rec
            })

    repos.commit(db)

    return {
        "ok": True,
        "issue": issue,
        "recommended": {"tier": rec.tier_code, "arm": rec.arm_code},
        "tiers": responses,
        "author_present": [p.author_code for p in author_preds],
    }
