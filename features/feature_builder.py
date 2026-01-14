from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd

from infra.param_store import require_param
from infra import repos
from sqlalchemy.orm import Session


def _dedup_sorted(xs: List[int]) -> List[int]:
    return sorted(set(int(x) for x in xs))


def _calc_hist_stats(prior_draws: list[list[int]], n_min: int, n_max: int, window_k: int = 30) -> tuple[dict[int,int], dict[int,int]]:
    """Return (freq_last_k, gap_since_last) for numbers in [n_min..n_max]."""
    freq = {n: 0 for n in range(n_min, n_max + 1)}
    gap = {n: 9999 for n in range(n_min, n_max + 1)}

    # freq on last k
    recent = prior_draws[-window_k:] if len(prior_draws) > window_k else prior_draws
    for d in recent:
        for n in d:
            if n_min <= n <= n_max:
                freq[n] += 1

    # gap since last occurrence
    for n in range(n_min, n_max + 1):
        g = 9999
        for idx in range(len(prior_draws)-1, -1, -1):
            if n in prior_draws[idx]:
                g = len(prior_draws) - 1 - idx
                break
        gap[n] = g
    return freq, gap


def build_features_for_issue(
    db: Session,
    game_code: str,
    issue: str,
    target_area: str,  # front/back
    include_label: bool,
    use_draw_issue_for_label: str | None = None,
) -> tuple[pd.DataFrame, pd.Series | None, dict]:
    """Build number-level features for a given issue.

    If include_label=True, labels come from draw_result of use_draw_issue_for_label or issue.
    For training: for each historical issue i, features are built from author predictions of issue i
    and history draws strictly before i.
    """
    game_def = require_param(db, "game", game_code, "definition")
    if target_area == "front":
        n_min, n_max = game_def["front_range"]
        pick = int(game_def["front_pick"])
    else:
        n_min, n_max = game_def["back_range"]
        pick = int(game_def["back_pick"])

    # gather author predictions for this issue
    preds = repos.list_author_preds(db, game_code, issue)
    present_authors = [p.author_code for p in preds]
    author_front_pools = {p.author_code: set(p.front_pool) for p in preds}
    author_back_pools = {p.author_code: set(p.back_pool) for p in preds}

    # build prior draws (strictly before this issue)
    all_draws = repos.list_draws(db, game_code, limit=5000)
    # sort by issue string (assuming numeric-like); safe sort key:
    def key_issue(x): 
        try: return int(x.issue)
        except: return 0
    all_draws_sorted = sorted(all_draws, key=key_issue)
    prior = []
    for dr in all_draws_sorted:
        # strictly smaller issue
        try:
            if int(dr.issue) < int(issue):
                prior.append(list(dr.front_nums if target_area=="front" else dr.back_nums))
        except Exception:
            # fallback: lex compare
            if dr.issue < issue:
                prior.append(list(dr.front_nums if target_area=="front" else dr.back_nums))

    freq_k, gap = _calc_hist_stats(prior, n_min, n_max, window_k=30)

    # consensus counts (for this issue) from author pools
    from collections import Counter
    cnt_in = Counter()
    for a in preds:
        pool = a.front_pool if target_area=="front" else a.back_pool
        cnt_in.update(pool)

    # near and between counts
    def near_cnt(n: int, pool: set[int]) -> int:
        return int((n-1) in pool or (n+1) in pool)

    def between_cnt(n: int, pool: set[int]) -> int:
        return int((n-1) in pool and (n+1) in pool)

    rows = []
    for n in range(n_min, n_max + 1):
        row = {
            "num": n,
            "author_present_cnt": len(present_authors),
            "authors_include_cnt": int(cnt_in.get(n, 0)),
            "freq_last_30": int(freq_k[n]),
            "gap_since_last": int(gap[n]),
        }

        # per-author flags
        for a in sorted(set(present_authors)):
            pool = author_front_pools[a] if target_area=="front" else author_back_pools[a]
            row[f"in_{a}"] = int(n in pool)
            row[f"near_{a}"] = near_cnt(n, pool)
            row[f"between_{a}"] = between_cnt(n, pool)

        rows.append(row)

    df = pd.DataFrame(rows)
    # fill missing per-author cols with 0 (when authors missing)
    for a in ["A108","A099","A705"]:
        for pref in ["in_","near_","between_"]:
            c = f"{pref}{a}"
            if c not in df.columns:
                df[c] = 0

    # labels
    y = None
    meta = {"n_min": n_min, "n_max": n_max, "pick": pick, "present_authors": present_authors}
    if include_label:
        label_issue = use_draw_issue_for_label or issue
        dr = repos.get_draw(db, game_code, label_issue)
        if dr is None:
            raise ValueError(f"Missing draw_result for label issue {label_issue}")
        drawn = set(dr.front_nums if target_area=="front" else dr.back_nums)
        y = df["num"].apply(lambda x: 1 if int(x) in drawn else 0)

    return df, y, meta


def build_training_dataset(db: Session, game_code: str, target_area: str) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    """Build dataset across historical issues where both draw and at least one author prediction exist."""
    preds = repos.list_author_preds_by_game(db, game_code, limit=20000)
    issues = sorted({p.issue for p in preds}, key=lambda s: int(s) if s.isdigit() else s)
    Xs = []
    ys = []
    used_issues = []

    for issue in issues:
        # must have draw result of this issue for label
        dr = repos.get_draw(db, game_code, issue)
        if dr is None:
            continue
        # must have at least one prediction
        if not repos.list_author_preds(db, game_code, issue):
            continue
        df, y, _ = build_features_for_issue(db, game_code, issue, target_area, include_label=True, use_draw_issue_for_label=issue)
        Xs.append(df.drop(columns=["num"]))
        ys.append(y)
        used_issues.append(issue)

    if not Xs:
        raise ValueError("No training data: need at least some issues with both draw_result and author_prediction")
    X = pd.concat(Xs, ignore_index=True)
    y = pd.concat(ys, ignore_index=True)
    return X, y, used_issues
