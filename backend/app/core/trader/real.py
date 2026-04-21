"""实盘：通过 CCXT 下单。"""

from __future__ import annotations

import asyncio
from typing import Any

import ccxt

from app.core.decision.models import Action, Decision
from app.core.trader.base import ExecutionResult, Trader


def _sync_execute(exchange: ccxt.Exchange, decision: Decision) -> ExecutionResult:
    if decision.action == Action.HOLD:
        return ExecutionResult(True, "hold，无操作")

    symbol = decision.symbol
    try:
        if decision.action in (Action.OPEN_LONG, Action.OPEN_SHORT):
            side = "buy" if decision.action == Action.OPEN_LONG else "sell"
            ticker = exchange.fetch_ticker(symbol)
            price = float(ticker["last"] or ticker["close"])
            amount = decision.size_quote / price if price else 0
            if amount <= 0:
                return ExecutionResult(False, "计算数量失败")
            order = exchange.create_order(
                symbol,
                "market",
                side,
                amount,
                None,
                {"reduceOnly": False},
            )
            return ExecutionResult(True, f"实盘下单成功 {side}", dict(order))

        if decision.action == Action.CLOSE:
            positions = exchange.fetch_positions([symbol])
            if not positions:
                return ExecutionResult(False, "无持仓")
            pos = positions[0]
            raw_sz = pos.get("contracts") or pos.get("size") or 0
            contracts = abs(float(raw_sz))
            if contracts <= 0:
                return ExecutionResult(False, "持仓数量为 0")
            side = "sell" if float(raw_sz) > 0 else "buy"
            order = exchange.create_order(
                symbol,
                "market",
                side,
                contracts,
                None,
                {"reduceOnly": True},
            )
            return ExecutionResult(True, "平仓订单已提交", dict(order))

        return ExecutionResult(False, f"未支持 action: {decision.action}")
    except Exception as e:
        return ExecutionResult(False, str(e), {"error": str(e)})


class RealTrader(Trader):
    mode = "real"

    def __init__(self, exchange: ccxt.Exchange) -> None:
        self.exchange = exchange

    async def execute(self, decision: Decision) -> ExecutionResult:
        return await asyncio.to_thread(_sync_execute, self.exchange, decision)

    def place_stop_orders(self, symbol: str, stop_loss: float | None, take_profit: float | None) -> list[dict[str, Any]]:
        """在交易所挂止损/止盈（依交易所支持情况，可能为 STOP_MARKET）。"""
        out: list[dict[str, Any]] = []
        try:
            if stop_loss is not None:
                o = self.exchange.create_order(
                    symbol,
                    "STOP_MARKET",
                    "sell",
                    0,
                    None,
                    {"stopPrice": stop_loss, "reduceOnly": True},
                )
                out.append(dict(o))
            if take_profit is not None:
                o = self.exchange.create_order(
                    symbol,
                    "TAKE_PROFIT_MARKET",
                    "sell",
                    0,
                    None,
                    {"stopPrice": take_profit, "reduceOnly": True},
                )
                out.append(dict(o))
        except Exception as e:
            out.append({"error": str(e)})
        return out
