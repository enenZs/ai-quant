"""决策与订单查询。"""

from __future__ import annotations

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.db.models import DecisionLog, OrderRecord

from fastapi import APIRouter, Depends


router = APIRouter(tags=["logs"])


class DecisionOut(BaseModel):
    id: int
    strategy_id: int | None
    parsed_action: str | None
    confidence: float | None
    risk_passed: bool
    executed: bool
    execution_message: str | None

    class Config:
        from_attributes = True


@router.get("/api/decisions", response_model=list[DecisionOut])
async def list_decisions(limit: int = 50, session: AsyncSession = Depends(get_db)) -> list[DecisionLog]:
    r = await session.execute(select(DecisionLog).order_by(DecisionLog.id.desc()).limit(limit))
    return list(r.scalars().all())


@router.get("/api/orders")
async def list_orders(limit: int = 50, session: AsyncSession = Depends(get_db)) -> list[dict]:
    r = await session.execute(select(OrderRecord).order_by(OrderRecord.id.desc()).limit(limit))
    rows = r.scalars().all()
    return [
        {
            "id": o.id,
            "strategy_id": o.strategy_id,
            "mode": o.mode,
            "symbol": o.symbol,
            "side": o.side,
            "status": o.status,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in rows
    ]
