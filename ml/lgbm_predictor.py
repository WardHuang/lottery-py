from __future__ import annotations

import pandas as pd
from sqlalchemy.orm import Session
from infra import repos
from ml.model_store import load_model
from features.feature_builder import build_features_for_issue


def predict_probs(db: Session, game_code: str, issue: str, area: str) -> dict[int, float]:
    run = repos.latest_model_run(db, game_code, area)
    if run is None:
        raise ValueError(f"No trained model for {game_code}/{area}. Call /train first or /predict (it can auto-train).")
    model = load_model(run.model_path)

    df, _, meta = build_features_for_issue(db, game_code, issue, area, include_label=False)
    X = df.drop(columns=["num"])
    p = model.predict_proba(X)[:, 1]

    probs = {int(n): float(pp) for n, pp in zip(df["num"].tolist(), p)}
    return probs
