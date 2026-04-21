"""模拟盘：本地余额与持仓。"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from app.core.decision.models import Action, Decision
from app.core.trader.base import ExecutionResult, Trader


@dataclass
class PaperPosition:
    symbol: str
    side: str  # long | short
    size_quote: float
    entry_price: float
    leverage: int = 1


@dataclass
class PaperAccount:
    balance_quote: float = 100_000.0
    positions: dict[str, PaperPosition] = field(default_factory=dict)
    fee_rate: float = 0.0004
    slippage: float = 0.0005

    def _key(self, symbol: str) -> str:
        return symbol


class PaperTrader(Trader):
    mode = "paper"

    def __init__(self, account: PaperAccount | None = None, last_price_resolver: Any = None) -> None:
        self.account = account or PaperAccount()
        # last_price_resolver: async callable(symbol) -> float
        self._last_price_resolver = last_price_resolver

    async def _resolve_price(self, symbol: str) -> float:
        if self._last_price_resolver:
            return float(await self._last_price_resolver(symbol))
        raise RuntimeError("PaperTrader 需要 last_price_resolver 才能撮合")

    async def execute(self, decision: Decision) -> ExecutionResult:
        if decision.action == Action.HOLD:
            return ExecutionResult(True, "hold，无操作")

        price = await self._resolve_price(decision.symbol)
        # 简单滑点：做多买入略贵，做空卖出略便宜
        if decision.action == Action.OPEN_LONG:
            fill = price * (1 + self.account.slippage)
        elif decision.action == Action.OPEN_SHORT:
            fill = price * (1 - self.account.slippage)
        else:
            fill = price
        if decision.action in (Action.OPEN_LONG, Action.OPEN_SHORT):
            fee = decision.size_quote * self.account.fee_rate
            if self.account.balance_quote < decision.size_quote + fee:
                return ExecutionResult(False, "模拟余额不足")
            self.account.balance_quote -= decision.size_quote + fee
            side = "long" if decision.action == Action.OPEN_LONG else "short"
            self.account.positions[self.account._key(decision.symbol)] = PaperPosition(
                symbol=decision.symbol,
                side=side,
                size_quote=decision.size_quote,
                entry_price=fill,
                leverage=decision.leverage,
            )
            return ExecutionResult(
                True,
                f"模拟开仓 {side} {decision.symbol} @ {fill:.4f} 名义 {decision.size_quote}",
                {"fill": fill, "fee": fee},
            )
        if decision.action == Action.CLOSE:
            key = self.account._key(decision.symbol)
            if key not in self.account.positions:
                return ExecutionResult(False, "无持仓可平")
            pos = self.account.positions.pop(key)
            pnl = (fill - pos.entry_price) / pos.entry_price * pos.size_quote
            if pos.side == "short":
                pnl = -pnl
            fee = pos.size_quote * self.account.fee_rate
            self.account.balance_quote += pos.size_quote + pnl - fee
            return ExecutionResult(
                True,
                f"模拟平仓 {decision.symbol} PnL≈{pnl:.2f}",
                {"pnl": pnl, "fee": fee},
            )
        return ExecutionResult(False, f"未实现的 action: {decision.action}")


def run_sync_coro(coro):
    """CLI 同步环境跑 async。"""
    return asyncio.get_event_loop().run_until_complete(coro)
