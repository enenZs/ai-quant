"""CCXT 交易所封装。"""

from __future__ import annotations

import ccxt


def create_exchange(
    exchange_id: str,
    api_key: str | None = None,
    secret: str | None = None,
    password: str | None = None,
    *,
    sandbox: bool = False,
    default_type: str = "swap",
) -> ccxt.Exchange:
    """创建 CCXT 交易所实例。default_type: spot | swap | future（依交易所而定）。"""
    if not hasattr(ccxt, exchange_id):
        raise ValueError(f"不支持的交易所: {exchange_id}")

    klass = getattr(ccxt, exchange_id)
    config: dict = {
        "enableRateLimit": True,
        "options": {"defaultType": default_type},
    }
    if api_key and secret:
        config["apiKey"] = api_key
        config["secret"] = secret
    if password:
        config["password"] = password

    ex = klass(config)
    if sandbox and hasattr(ex, "set_sandbox_mode"):
        ex.set_sandbox_mode(True)
    return ex


def fetch_ohlcv_sync(
    exchange: ccxt.Exchange,
    symbol: str,
    timeframe: str = "1h",
    limit: int = 100,
) -> list[list]:
    """同步拉取 K 线 [timestamp, open, high, low, close, volume]。"""
    return exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
