"""策略 CRUD 与手动触发。"""

from __future__ import annotations

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.api.broadcast import hub
from app.config import get_settings
from app.db.models import Strategy
from app.engine import reload_jobs
from app.services.strategy_runner import run_strategy_once

from fastapi import APIRouter, Depends, HTTPException


router = APIRouter(prefix="/api/strategies", tags=["strategies"])


class StrategyCreate(BaseModel):
    name: str
    symbol: str = "BTC/USDT:USDT"
    timeframe: str = "1h"
    system_prompt: str | None = None
    user_prompt_template: str
    trigger_type: str = "interval"
    trigger_config: dict = Field(default_factory=dict)
    min_confidence: float = 0.55
    max_size_quote: float = 10_000
    enabled: bool = True


class StrategyOut(BaseModel):
    id: int
    name: str
    symbol: str
    timeframe: str
    trigger_type: str
    enabled: bool

    class Config:
        from_attributes = True


@router.get("", response_model=list[StrategyOut])
async def list_strategies(session: AsyncSession = Depends(get_db)) -> list[Strategy]:
    r = await session.execute(select(Strategy))
    return list(r.scalars().all())


@router.post("", response_model=StrategyOut)
async def create_strategy(body: StrategyCreate, session: AsyncSession = Depends(get_db)) -> Strategy:
    s = Strategy(
        name=body.name,
        symbol=body.symbol,
        timeframe=body.timeframe,
        system_prompt=body.system_prompt or "",
        user_prompt_template=body.user_prompt_template,
        trigger_type=body.trigger_type,
        trigger_config=body.trigger_config,
        min_confidence=body.min_confidence,
        max_size_quote=body.max_size_quote,
        enabled=body.enabled,
    )
    session.add(s)
    await session.commit()
    await session.refresh(s)
    return s


@router.post("/engine/reload")
async def reload_engine(session: AsyncSession = Depends(get_db)) -> dict:
    await reload_jobs(session)
    return {"ok": True}


@router.post("/{strategy_id}/run")
async def run_manual(
    strategy_id: int,
    dry_run: bool = True,
    session: AsyncSession = Depends(get_db),
) -> dict:
    s = await session.get(Strategy, strategy_id)
    if not s:
        raise HTTPException(404, "strategy not found")
    settings = get_settings()
    result = await run_strategy_once(session, settings, s, dry_run=dry_run, trading_mode=settings.default_trading_mode)
    await hub.publish({"type": "decision", "strategy_id": strategy_id, "result": result})
    return result
