from __future__ import annotations

from sqlalchemy.orm import Session
from sqlalchemy import select, delete
from sqlalchemy.dialects.postgresql import insert
from infra.models import (
    DrawResult, AuthorPrediction, EvalAuthor,
    RuleDefinition, RuleStat, RuleMatch,
    ModelRun, BanditArmStat, AiPrediction
)


def upsert_draw(db: Session, game_code: str, issue: str, draw_date, front_nums: list[int], back_nums: list[int], raw_json: dict | None):
    stmt = insert(DrawResult).values(
        game_code=game_code, issue=issue, draw_date=draw_date,
        front_nums=front_nums, back_nums=back_nums, raw_json=raw_json
    ).on_conflict_do_update(
        index_elements=["game_code", "issue"],
        set_=dict(draw_date=draw_date, front_nums=front_nums,
                  back_nums=back_nums, raw_json=raw_json)
    )
    db.execute(stmt)
    db.commit()


def get_draw(db: Session, game_code: str, issue: str) -> DrawResult | None:
    return db.execute(select(DrawResult).where(DrawResult.game_code == game_code, DrawResult.issue == issue)).scalar_one_or_none()


def get_latest_draw(db: Session, game_code: str) -> DrawResult | None:
    """获取某个游戏最新的开奖记录"""
    return db.execute(
        select(DrawResult)
        .where(DrawResult.game_code == game_code)
        .order_by(DrawResult.issue.desc())
        .limit(1)
    ).scalar_one_or_none()


def list_draws(db: Session, game_code: str, limit: int = 2000) -> list[DrawResult]:
    return list(db.execute(
        select(DrawResult).where(DrawResult.game_code == game_code).order_by(
            DrawResult.issue.asc()).limit(limit)
    ).scalars())


def upsert_author_pred(
    db: Session, game_code: str, issue: str, author_code: str, source: str,
    front_pool: list[int], back_pool: list[int],
    article_url: str | None = None, title: str | None = None, published_at=None, raw_text: str | None = None
):
    stmt = insert(AuthorPrediction).values(
        game_code=game_code, issue=issue, author_code=author_code, source=source,
        article_url=article_url, title=title, published_at=published_at,
        front_pool=front_pool, back_pool=back_pool, raw_text=raw_text
    ).on_conflict_do_update(
        index_elements=["game_code", "issue", "author_code", "source"],
        set_=dict(front_pool=front_pool, back_pool=back_pool, article_url=article_url,
                  title=title, published_at=published_at, raw_text=raw_text)
    )
    db.execute(stmt)
    db.commit()


def list_author_preds(db: Session, game_code: str, issue: str) -> list[AuthorPrediction]:
    return list(db.execute(
        select(AuthorPrediction).where(AuthorPrediction.game_code ==
                                       game_code, AuthorPrediction.issue == issue)
    ).scalars())


def list_author_preds_by_game(db: Session, game_code: str, limit: int = 5000) -> list[AuthorPrediction]:
    return list(db.execute(
        select(AuthorPrediction).where(AuthorPrediction.game_code ==
                                       game_code).order_by(AuthorPrediction.issue.asc()).limit(limit)
    ).scalars())


def upsert_eval_author(db: Session, game_code: str, issue: str, author_code: str, hit_front: int, hit_back: int, near_front: int, near_back: int, detail_json: dict):
    stmt = insert(EvalAuthor).values(
        game_code=game_code, issue=issue, author_code=author_code,
        hit_front=hit_front, hit_back=hit_back, near_front=near_front, near_back=near_back,
        detail_json=detail_json
    ).on_conflict_do_update(
        index_elements=["game_code", "issue", "author_code"],
        set_=dict(hit_front=hit_front, hit_back=hit_back,
                  near_front=near_front, near_back=near_back, detail_json=detail_json)
    )
    db.execute(stmt)
    db.commit()


def list_eval_authors(db: Session, game_code: str, issue: str) -> list[EvalAuthor]:
    return list(db.execute(select(EvalAuthor).where(EvalAuthor.game_code == game_code, EvalAuthor.issue == issue)).scalars())


def list_rule_defs(db: Session, game_code: str) -> list[RuleDefinition]:
    return list(db.execute(select(RuleDefinition).where(RuleDefinition.game_code == game_code, RuleDefinition.enabled == True)).scalars())


def get_rule_stat(db: Session, game_code: str, author_code: str | None, rule_code: str) -> RuleStat | None:
    return db.execute(select(RuleStat).where(
        RuleStat.game_code == game_code, RuleStat.author_code == author_code, RuleStat.rule_code == rule_code
    )).scalar_one_or_none()


def upsert_rule_stat(db: Session, game_code: str, author_code: str | None, rule_code: str, support: float, success: float, weight: float):
    stmt = insert(RuleStat).values(
        game_code=game_code, author_code=author_code, rule_code=rule_code,
        support=support, success=success, weight=weight
    ).on_conflict_do_update(
        index_elements=["game_code", "author_code", "rule_code"],
        set_=dict(support=support, success=success, weight=weight)
    )
    db.execute(stmt)


def insert_rule_match(db: Session, game_code: str, issue: str, target_type: str, target_key: str, matched_rules: dict):
    db.add(RuleMatch(game_code=game_code, issue=issue, target_type=target_type,
           target_key=target_key, matched_rules=matched_rules))


def clear_rule_matches(db: Session, game_code: str, issue: str):
    db.execute(delete(RuleMatch).where(
        RuleMatch.game_code == game_code, RuleMatch.issue == issue))


def add_model_run(db: Session, game_code: str, area: str, version: str, train_end_issue: str | None, params_json: dict, metrics_json: dict, model_path: str):
    db.add(ModelRun(game_code=game_code, area=area, version=version, train_end_issue=train_end_issue,
           params_json=params_json, metrics_json=metrics_json, model_path=model_path))
    db.commit()


def latest_model_run(db: Session, game_code: str, area: str) -> ModelRun | None:
    return db.execute(select(ModelRun).where(ModelRun.game_code == game_code, ModelRun.area == area).order_by(ModelRun.created_at.desc())).scalar_one_or_none()


def get_or_create_bandit(db: Session, game_code: str, tier_code: str, arm_code: str) -> BanditArmStat:
    row = db.execute(select(BanditArmStat).where(
        BanditArmStat.game_code == game_code, BanditArmStat.tier_code == tier_code, BanditArmStat.arm_code == arm_code
    )).scalar_one_or_none()
    if row is not None:
        return row
    row = BanditArmStat(game_code=game_code, tier_code=tier_code,
                        arm_code=arm_code, alpha=1.0, beta=1.0, pulls=0, reward_sum=0.0)
    db.add(row)
    db.commit()
    return row


def update_bandit(db: Session, row: BanditArmStat):
    db.add(row)
    db.commit()


def clear_ai_predictions(db: Session, game_code: str, issue: str):
    db.execute(delete(AiPrediction).where(
        AiPrediction.game_code == game_code, AiPrediction.issue == issue))
    db.commit()


def insert_ai_prediction(db: Session, game_code: str, issue: str, tier_code: str, arm_code: str, front_pool: list[int], back_pool: list[int], tickets_json: dict, evidence_json: dict, recommended: bool):
    db.add(AiPrediction(
        game_code=game_code, issue=issue, tier_code=tier_code, arm_code=arm_code,
        front_pool=front_pool, back_pool=back_pool, tickets_json=tickets_json, evidence_json=evidence_json,
        recommended=recommended
    ))


def list_ai_predictions(db: Session, game_code: str, issue: str) -> list[AiPrediction]:
    return list(db.execute(select(AiPrediction).where(AiPrediction.game_code == game_code, AiPrediction.issue == issue).order_by(AiPrediction.tier_code.asc(), AiPrediction.arm_code.asc())).scalars())


def commit(db: Session):
    db.commit()
