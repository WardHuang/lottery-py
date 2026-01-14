from __future__ import annotations

import os
import joblib
from app.settings import settings

def ensure_dir(p: str):
    os.makedirs(p, exist_ok=True)

def model_path(game_code: str, area: str, version: str) -> str:
    d = os.path.join(settings.model_dir, game_code, area)
    ensure_dir(d)
    return os.path.join(d, f"model_{version}.pkl")

def save_model(path: str, obj):
    ensure_dir(os.path.dirname(path))
    joblib.dump(obj, path)

def load_model(path: str):
    return joblib.load(path)
