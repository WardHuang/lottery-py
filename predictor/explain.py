from __future__ import annotations

from typing import Dict, List, Tuple
from sqlalchemy.orm import Session
from infra import repos
from infra.param_store import require_param


def build_number_evidence(
    db: Session,
    game_code: str,
    issue: str,
    area: str,
    num: int,
    prob: float,
    author_pools: dict[str, set[int]],
    consensus_cnt: int,
) -> list[dict]:
    """Return evidence list for a number. Guarantees at least one C-level evidence (STAT_PROB)."""
    rules = repos.list_rule_defs(db, game_code)
    # weights from rule_stat (author-specific) + global
    # We'll attach both stat weight and local reason.
    evidence = []

    # helper get weight
    def w(author: str | None, rule_code: str) -> float:
        row = repos.get_rule_stat(db, game_code, author, rule_code)
        return float(row.weight) if row else 0.0

    # HIT (A) per author
    hit_authors = [a for a, pool in author_pools.items() if num in pool]
    if hit_authors:
        for a in hit_authors:
            evidence.append({
                "rule": "HIT",
                "level": "A",
                "author": a,
                "weight": w(a, "HIT"),
                "reason": f"{a} 号池包含 {num}"
            })

    # CONSENSUS (A) global
    if consensus_cnt >= 2:
        evidence.append({
            "rule": "CONSENSUS",
            "level": "A",
            "author": None,
            "weight": w(None, "CONSENSUS"),
            "reason": f"多作者一致包含 {num}（{consensus_cnt}位作者）"
        })

    # NEAR (B) / BETWEEN (B)
    near_authors = []
    between_authors = []
    for a, pool in author_pools.items():
        if (num - 1) in pool or (num + 1) in pool:
            near_authors.append(a)
        if (num - 1) in pool and (num + 1) in pool:
            between_authors.append(a)

    for a in near_authors:
        evidence.append({
            "rule": "NEAR",
            "level": "B",
            "author": a,
            "weight": w(a, "NEAR"),
            "reason": f"{a} 号池含相邻号（{num-1}或{num+1}）"
        })

    for a in between_authors:
        evidence.append({
            "rule": "BETWEEN",
            "level": "B",
            "author": a,
            "weight": w(a, "BETWEEN"),
            "reason": f"{a} 号池含夹心号（{num-1}与{num+1}）"
        })

    # STAT_PROB (C) always include
    evidence.append({
        "rule": "STAT_PROB",
        "level": "C",
        "author": None,
        "weight": 0.0,
        "reason": f"模型/统计概率较高：p={prob:.4f}"
    })

    # sort: A then B then C
    level_rank = {"A": 0, "B": 1, "C": 2}
    evidence.sort(key=lambda e: (level_rank.get(e["level"], 9), -abs(float(e.get("weight", 0.0)))))
    return evidence
