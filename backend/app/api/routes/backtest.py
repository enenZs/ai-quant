"""简易回测占位（Phase 5）：历史 K 线 + 简单买入持有基准。"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import pandas as pd
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.config import get_settings
from app.core.exchange.ccxt_client import create_exchange, fetch_ohlcv_sync
from app.db.models import BacktestRun

from fastapi import APIRouter, Depends


router = APIRouter(prefix="/api/backtest", tags=["backtest"])


class BacktestRequest(BaseModel):
    name: str = "run1"
    symbol: str = "BTC/USDT:USDT"
    timeframe: str = "1d"
    limit: int = Field(180, ge=10, le=1000)


@router.post("/simple")
async def run_simple_backtest(body: BacktestRequest, session: AsyncSession = Depends(get_db)) -> dict:
    settings = get_settings()
    ex = create_exchange(settings.default_exchange_id)

    def _fetch():
        return fetch_ohlcv_sync(ex, body.symbol, body.timeframe, body.limit)

    ohlcv = await asyncio.to_thread(_fetch)
    df = pd.DataFrame(ohlcv, columns=["ts", "open", "high", "low", "close", "volume"])
    ret = (df["close"].iloc[-1] / df["close"].iloc[0]) - 1.0
    metrics = {
        "buy_hold_return": float(ret),
        "bars": len(df),
        "start": datetime.fromtimestamp(df["ts"].iloc[0] / 1000, tz=timezone.utc).isoformat(),
        "end": datetime.fromtimestamp(df["ts"].iloc[-1] / 1000, tz=timezone.utc).isoformat(),
    }
    run = BacktestRun(
        name=body.name,
        symbol=body.symbol,
        timeframe=body.timeframe,
        params_json={"limit": body.limit},
        metrics_json=metrics,
    )
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return {"id": run.id, "metrics": metrics}
