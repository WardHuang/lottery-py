from __future__ import annotations
from sqlalchemy.orm import Session
from sqlalchemy import select
from infra.models import SysParam

def get_param(db: Session, namespace: str, scope: str, key: str) -> dict | None:
    row = db.execute(
        select(SysParam).where(SysParam.namespace == namespace, SysParam.scope == scope, SysParam.key == key)
    ).scalar_one_or_none()
    return None if row is None else row.value_json

def require_param(db: Session, namespace: str, scope: str, key: str) -> dict:
    v = get_param(db, namespace, scope, key)
    if v is None:
        raise ValueError(f"Missing sys_param: {namespace}/{scope}/{key}")
    return v
