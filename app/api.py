from __future__ import annotations
from infra import repos
from app.services import crawl_draws, crawl_authors_17500_dlt, analyze_issue, predict_issue
from infra.db import get_db
import logging
from sqlalchemy.orm import Session
from fastapi import FastAPI, Depends

# 必须在最前面配置日志
from app.logging_config import configure_logging
configure_logging()


logger = logging.getLogger(__name__)
app = FastAPI(title="Lottery AI (E+F)")

logger.info("="*60)
logger.info("应用启动 - Lottery AI (E+F)")
logger.info("="*60)


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/crawl/draws/{game_code}")
async def api_crawl_draws(
    game_code: str,
    mode: str = "incremental",  # 'full' or 'incremental'
    limit: int = 30,  # 爬取数量限制
    db: Session = Depends(get_db)
):
    """
    爬取开奖结果

    Args:
        game_code: 游戏代码 (dlt/ssq)
        mode: 爬取模式 ('incremental'=增量 / 'full'=全量)
        limit: 爬取数量限制 (默认30期)
    """
    return await crawl_draws(db, game_code, mode=mode, limit=limit)


@app.post("/crawl/authors/{game_code}")
async def api_crawl_authors(game_code: str, db: Session = Depends(get_db)):
    if game_code != "dlt":
        raise ValueError(
            "Only dlt author crawler is configured (17500). Extend via sys_param.")
    return await crawl_authors_17500_dlt(db)


@app.post("/analyze/{game_code}/{issue}")
def api_analyze(game_code: str, issue: str, db: Session = Depends(get_db)):
    return analyze_issue(db, game_code, issue)


@app.post("/predict/{game_code}/{issue}")
def api_predict(game_code: str, issue: str, db: Session = Depends(get_db)):
    return predict_issue(db, game_code, issue)


@app.get("/draw/{game_code}/{issue}")
def api_get_draw(game_code: str, issue: str, db: Session = Depends(get_db)):
    dr = repos.get_draw(db, game_code, issue)
    if dr is None:
        return {"ok": False, "error": "not found"}
    return {"ok": True, "game_code": dr.game_code, "issue": dr.issue, "draw_date": str(dr.draw_date) if dr.draw_date else None, "front": list(dr.front_nums), "back": list(dr.back_nums)}


@app.get("/authors/{game_code}/{issue}")
def api_get_authors(game_code: str, issue: str, db: Session = Depends(get_db)):
    preds = repos.list_author_preds(db, game_code, issue)
    return {"ok": True, "count": len(preds), "items": [
        {"author": p.author_code, "source": p.source, "front_pool": p.front_pool,
            "back_pool": p.back_pool, "url": p.article_url, "title": p.title}
        for p in preds
    ]}


@app.get("/ai/{game_code}/{issue}")
def api_get_ai(game_code: str, issue: str, db: Session = Depends(get_db)):
    items = repos.list_ai_predictions(db, game_code, issue)
    return {"ok": True, "count": len(items), "items": [
        {
            "tier": a.tier_code, "arm": a.arm_code, "recommended": a.recommended,
            "front_pool": a.front_pool, "back_pool": a.back_pool,
            "tickets": a.tickets_json.get("tickets", []),
            "evidence": a.evidence_json
        } for a in items
    ]}
