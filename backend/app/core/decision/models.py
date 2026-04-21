"""AI 结构化决策（Pydantic）。"""

from enum import Enum

from pydantic import BaseModel, Field


class Action(str, Enum):
    OPEN_LONG = "open_long"
    OPEN_SHORT = "open_short"
    CLOSE = "close"
    ADJUST = "adjust"
    HOLD = "hold"


class Decision(BaseModel):
    action: Action
    symbol: str = Field(..., examples=["BTC/USDT:USDT"])
    size_quote: float = Field(0, ge=0, description="下单名义金额（计价货币，如 USDT）")
    leverage: int = Field(1, ge=1, le=125)
    stop_loss: float | None = None
    take_profit: float | None = None
    confidence: float = Field(..., ge=0, le=1)
    reason: str = Field(..., description="简要理由")
