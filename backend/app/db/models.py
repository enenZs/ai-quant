"""ORM 模型。"""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TriggerType(str, enum.Enum):
    KLINE_CLOSE = "kline_close"
    INTERVAL = "interval"
    EVENT = "event"


class TradingMode(str, enum.Enum):
    PAPER = "paper"
    REAL = "real"


class ExchangeAccount(Base):
    __tablename__ = "exchange_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128))
    exchange_id: Mapped[str] = mapped_column(String(64))
    api_key_enc: Mapped[str] = mapped_column(Text)
    secret_enc: Mapped[str] = mapped_column(Text)
    password_enc: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sandbox: Mapped[bool] = mapped_column(Boolean, default=False)
    default_type: Mapped[str] = mapped_column(String(32), default="swap")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AIProviderRow(Base):
    __tablename__ = "ai_providers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64))
    provider: Mapped[str] = mapped_column(String(32))  # openai | anthropic | openrouter
    api_key_enc: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(128))
    extra_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Strategy(Base):
    __tablename__ = "strategies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128))
    symbol: Mapped[str] = mapped_column(String(64))
    timeframe: Mapped[str] = mapped_column(String(16), default="1h")
    system_prompt: Mapped[str] = mapped_column(Text)
    user_prompt_template: Mapped[str] = mapped_column(Text)
    trigger_type: Mapped[str] = mapped_column(String(32), default=TriggerType.INTERVAL.value)
    trigger_config: Mapped[dict] = mapped_column(JSON, default=dict)
    # e.g. {"cron": "*/15 * * * *"} or {"event_pct": 0.02} or {"timeframe": "1h"} for kline_close
    min_confidence: Mapped[float] = mapped_column(Float, default=0.55)
    max_size_quote: Mapped[float] = mapped_column(Float, default=10_000)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    exchange_account_id: Mapped[Optional[int]] = mapped_column(ForeignKey("exchange_accounts.id"), nullable=True)
    ai_provider_id: Mapped[Optional[int]] = mapped_column(ForeignKey("ai_providers.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    decisions: Mapped[list["DecisionLog"]] = relationship(back_populates="strategy")


class DecisionLog(Base):
    __tablename__ = "decision_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    strategy_id: Mapped[Optional[int]] = mapped_column(ForeignKey("strategies.id"), nullable=True)
    prompt_system: Mapped[str] = mapped_column(Text)
    prompt_user: Mapped[str] = mapped_column(Text)
    response_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parsed_action: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    executed: Mapped[bool] = mapped_column(Boolean, default=False)
    execution_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    strategy: Mapped[Optional[Strategy]] = relationship(back_populates="decisions")


class OrderRecord(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    strategy_id: Mapped[Optional[int]] = mapped_column(ForeignKey("strategies.id"), nullable=True)
    mode: Mapped[str] = mapped_column(String(16), default=TradingMode.PAPER.value)
    symbol: Mapped[str] = mapped_column(String(64))
    side: Mapped[str] = mapped_column(String(16))
    amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="created")
    raw: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class PaperAccountRow(Base):
    __tablename__ = "paper_account"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    balance_quote: Mapped[float] = mapped_column(Float, default=100_000.0)
    positions_json: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class BacktestRun(Base):
    __tablename__ = "backtest_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128))
    symbol: Mapped[str] = mapped_column(String(64))
    timeframe: Mapped[str] = mapped_column(String(16))
    params_json: Mapped[dict] = mapped_column(JSON, default=dict)
    metrics_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
