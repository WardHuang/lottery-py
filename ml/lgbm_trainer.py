from __future__ import annotations

import time
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, log_loss
import lightgbm as lgb

from sqlalchemy.orm import Session
from infra.param_store import require_param
from infra import repos
from ml.model_store import model_path, save_model
from features.feature_builder import build_training_dataset


def train_lgbm(db: Session, game_code: str, area: str) -> dict:
    params = require_param(db, "ml", game_code, "lgbm_params")
    X, y, used_issues = build_training_dataset(db, game_code, area)

    # split by rows (acceptable for small toy). For stricter time-series split, you can implement issue-based split.
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    model = lgb.LGBMClassifier(**params)
    model.fit(X_train, y_train)

    # metrics
    p_val = model.predict_proba(X_val)[:, 1]
    metrics = {
        "auc": float(roc_auc_score(y_val, p_val)) if len(set(y_val)) > 1 else None,
        "logloss": float(log_loss(y_val, p_val, labels=[0,1])),
        "rows": int(len(X)),
        "issues": int(len(set(used_issues))),
        "area": area,
    }

    version = str(int(time.time()))
    path = model_path(game_code, area, version)
    save_model(path, model)

    # record model run
    train_end_issue = max(used_issues, key=lambda s: int(s) if s.isdigit() else s) if used_issues else None
    repos.add_model_run(db, game_code, area, version, train_end_issue, params, metrics, path)
    return {"version": version, "path": path, "metrics": metrics}
