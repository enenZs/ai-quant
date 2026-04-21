"""单次策略执行：K 线 -> 提示词 -> AI -> 风控 -> 下单。"""

from __future__ import annotations

import asyncio
from typing import Any

import ccxt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.core.ai.factory import build_ai_provider
from app.core.decision.models import Action, Decision
from app.core.exchange.ccxt_client import create_exchange, fetch_ohlcv_sync
from app.core.market.indicators import add_common_indicators, dataframe_to_prompt_slice, ohlcv_to_dataframe
from app.core.risk.gates import RiskConfig, RiskGate
from app.core.security.crypto import decrypt_text
from app.core.strategy.template import DEFAULT_SYSTEM_PROMPT, render_prompt
from app.core.trader.paper import PaperAccount, PaperTrader
from app.core.trader.real import RealTrader
from app.db import models
from app.db.models import TriggerType


async def build_exchange_from_db(
    session: AsyncSession,
    settings: Settings,
    exchange_account_id: int | None,
) -> ccxt.Exchange:
    if exchange_account_id:
        row = await session.get(models.ExchangeAccount, exchange_account_id)
        if row:
            key = decrypt_text(row.api_key_enc, settings.secret_key)
            sec = decrypt_text(row.secret_enc, settings.secret_key)
            pwd = decrypt_text(row.password_enc, settings.secret_key) if row.password_enc else None
            return create_exchange(
                row.exchange_id,
                key,
                sec,
                pwd,
                sandbox=row.sandbox,
                default_type=row.default_type,
            )
    return create_exchange(settings.default_exchange_id)


def _price_resolver_factory(exchange: ccxt.Exchange):
    def sync(symbol: str) -> float:
        t = exchange.fetch_ticker(symbol)
        return float(t["last"] or t["close"])

    async def resolver(symbol: str) -> float:
        return await asyncio.to_thread(sync, symbol)

    return resolver


async def run_strategy_once(
    session: AsyncSession,
    settings: Settings,
    strategy: models.Strategy,
    *,
    dry_run: bool = False,
    trading_mode: str | None = None,
) -> dict[str, Any]:
    """执行一次策略：写入 DecisionLog。"""
    exchange = await build_exchange_from_db(session, settings, strategy.exchange_account_id)

    ohlcv = await asyncio.to_thread(
        fetch_ohlcv_sync,
        exchange,
        strategy.symbol,
        strategy.timeframe,
        120,
    )
    df = ohlcv_to_dataframe(ohlcv)
    df = add_common_indicators(df)
    kline_text = dataframe_to_prompt_slice(df, 24)

    # AI provider from DB or env
    ai_provider_name = "openai"
    api_key_override = None
    model_override = None
    if strategy.ai_provider_id:
        prow = await session.get(models.AIProviderRow, strategy.ai_provider_id)
        if prow:
            ai_provider_name = prow.provider
            api_key_override = decrypt_text(prow.api_key_enc, settings.secret_key)
            model_override = prow.model

    provider = build_ai_provider(
        settings,
        provider=ai_provider_name,
        api_key=api_key_override,
        model=model_override,
    )

    ctx = {
        "symbol": strategy.symbol,
        "timeframe": strategy.timeframe,
        "klines": kline_text,
        "indicators_note": "指标列见 klines 表格。",
    }
    user_prompt = render_prompt(strategy.user_prompt_template, ctx)
    system_prompt = strategy.system_prompt or DEFAULT_SYSTEM_PROMPT

    decision: Decision = await provider.decide(system_prompt, user_prompt)

    risk = RiskGate(
        RiskConfig(
            min_confidence=strategy.min_confidence,
            max_size_quote=strategy.max_size_quote,
        )
    )
    ok, risk_msg = risk.check(decision)

    log = models.DecisionLog(
        strategy_id=strategy.id,
        prompt_system=system_prompt,
        prompt_user=user_prompt,
        response_json=decision.model_dump_json(),
        parsed_action=decision.action.value,
        confidence=decision.confidence,
        risk_passed=ok,
        executed=False,
    )
    session.add(log)
    await session.flush()

    result_summary: dict[str, Any] = {
        "decision": decision.model_dump(),
        "risk_ok": ok,
        "risk_message": risk_msg,
        "dry_run": dry_run,
    }

    if not ok or dry_run or decision.action == Action.HOLD:
        log.execution_message = risk_msg if not ok else ("dry_run" if dry_run else "hold/skip")
        await session.commit()
        result_summary["executed"] = False
        return result_summary

    mode = trading_mode or settings.default_trading_mode
    if mode == "paper":
        paper_row = await session.execute(select(models.PaperAccountRow).where(models.PaperAccountRow.id == 1))
        prow = paper_row.scalar_one_or_none()
        if not prow:
            prow = models.PaperAccountRow(id=1, balance_quote=100_000.0, positions_json={})
            session.add(prow)
            await session.flush()
        acct = PaperAccount(balance_quote=prow.balance_quote)
        # restore positions from json simplified: skip full restore for skeleton
        trader = PaperTrader(acct, last_price_resolver=_price_resolver_factory(exchange))
        exec_result = await trader.execute(decision)
        log.executed = exec_result.success
        log.execution_message = exec_result.message
        prow.balance_quote = trader.account.balance_quote
        await session.commit()
        result_summary["executed"] = exec_result.success
        result_summary["execution"] = exec_result.message
        return result_summary

    # real
    real = RealTrader(exchange)
    exec_result = await real.execute(decision)
    log.executed = exec_result.success
    log.execution_message = exec_result.message
    if exec_result.success and decision.stop_loss is not None:
        await asyncio.to_thread(
            real.place_stop_orders,
            decision.symbol,
            decision.stop_loss,
            decision.take_profit,
        )
    ord_row = models.OrderRecord(
        strategy_id=strategy.id,
        mode="real",
        symbol=decision.symbol,
        side=decision.action.value,
        raw=exec_result.raw,
        status="filled" if exec_result.success else "error",
    )
    session.add(ord_row)
    await session.commit()
    result_summary["executed"] = exec_result.success
    result_summary["execution"] = exec_result.message
    return result_summary


async def ensure_sample_strategy(session: AsyncSession) -> None:
    """若无策略则插入示例（便于首次启动）。"""
    r = await session.execute(select(models.Strategy).limit(1))
    if r.scalar_one_or_none() is None:
        s = models.Strategy(
            name="示例 BTC 1h",
            symbol="BTC/USDT:USDT",
            timeframe="1h",
            system_prompt=DEFAULT_SYSTEM_PROMPT,
            user_prompt_template=(
                "交易对: {{ symbol }}，周期 {{ timeframe }}。\n"
                "最近 K 线与指标：\n{{ klines }}\n"
                "请给出结构化决策（倾向模拟小仓位试单）。"
            ),
            trigger_type=TriggerType.INTERVAL.value,
            trigger_config={"cron": "*/30 * * * *"},
            min_confidence=0.5,
            max_size_quote=100.0,
            enabled=True,
        )
        session.add(s)
        await session.commit()
