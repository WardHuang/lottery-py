from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Text, Boolean, Date, TIMESTAMP, Float, BigInteger, UniqueConstraint, Integer
from sqlalchemy.dialects.postgresql import JSONB, ARRAY
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


class SysParam(Base):
    __tablename__ = "sys_param"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    namespace: Mapped[str] = mapped_column(String, nullable=False)
    scope: Mapped[str] = mapped_column(String, nullable=False)
    key: Mapped[str] = mapped_column(String, nullable=False)
    value_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    updated_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("namespace", "scope", "key", name="uq_sys_param"),)


class DrawResult(Base):
    __tablename__ = "draw_result"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    issue: Mapped[str] = mapped_column(String, nullable=False)
    draw_date: Mapped[object | None] = mapped_column(Date, nullable=True)
    front_nums: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=False)
    back_nums: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=False)
    raw_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("game_code", "issue", name="uq_draw"),)


class AuthorPrediction(Base):
    __tablename__ = "author_prediction"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    issue: Mapped[str] = mapped_column(String, nullable=False)
    author_code: Mapped[str] = mapped_column(String, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    article_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    published_at: Mapped[object | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    front_pool: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=False)
    back_pool: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=False)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("game_code", "issue", "author_code", "source", name="uq_pred"),)


class EvalAuthor(Base):
    __tablename__ = "eval_author"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    issue: Mapped[str] = mapped_column(String, nullable=False)
    author_code: Mapped[str] = mapped_column(String, nullable=False)
    hit_front: Mapped[int] = mapped_column(Integer, nullable=False)
    hit_back: Mapped[int] = mapped_column(Integer, nullable=False)
    near_front: Mapped[int] = mapped_column(Integer, nullable=False)
    near_back: Mapped[int] = mapped_column(Integer, nullable=False)
    detail_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("game_code", "issue", "author_code", name="uq_eval_author"),)


class RuleDefinition(Base):
    __tablename__ = "rule_definition"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    rule_code: Mapped[str] = mapped_column(String, nullable=False)
    level: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    params_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)


class RuleStat(Base):
    __tablename__ = "rule_stat"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    author_code: Mapped[str | None] = mapped_column(String, nullable=True)
    rule_code: Mapped[str] = mapped_column(String, nullable=False)
    support: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    success: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    updated_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("game_code", "author_code", "rule_code", name="uq_rule_stat"),)


class RuleMatch(Base):
    __tablename__ = "rule_match"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    issue: Mapped[str] = mapped_column(String, nullable=False)
    target_type: Mapped[str] = mapped_column(String, nullable=False)
    target_key: Mapped[str] = mapped_column(String, nullable=False)
    matched_rules: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)


class ModelRun(Base):
    __tablename__ = "model_run"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    area: Mapped[str] = mapped_column(String, nullable=False)
    version: Mapped[str] = mapped_column(String, nullable=False)
    train_end_issue: Mapped[str | None] = mapped_column(String, nullable=True)
    params_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    metrics_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    model_path: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)


class BanditArmStat(Base):
    __tablename__ = "bandit_arm_stat"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    tier_code: Mapped[str] = mapped_column(String, nullable=False)
    arm_code: Mapped[str] = mapped_column(String, nullable=False)
    alpha: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    beta: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    pulls: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    reward_sum: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    updated_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("game_code", "tier_code", "arm_code", name="uq_bandit"),)


class AiPrediction(Base):
    __tablename__ = "ai_prediction"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game_code: Mapped[str] = mapped_column(String, nullable=False)
    issue: Mapped[str] = mapped_column(String, nullable=False)
    tier_code: Mapped[str] = mapped_column(String, nullable=False)
    arm_code: Mapped[str] = mapped_column(String, nullable=False)
    front_pool: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=False)
    back_pool: Mapped[list[int]] = mapped_column(ARRAY(Integer), nullable=False)
    tickets_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    evidence_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    recommended: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
