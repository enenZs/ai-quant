"""基于 pandas + pandas-ta 的技术指标。"""

from __future__ import annotations

import pandas as pd
import pandas_ta as ta


def ohlcv_to_dataframe(ohlcv: list[list]) -> pd.DataFrame:
    df = pd.DataFrame(
        ohlcv,
        columns=["timestamp", "open", "high", "low", "close", "volume"],
    )
    df["datetime"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    return df


def add_common_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """追加 RSI、MACD、布林带等常用指标（最后几行用于提示词）。"""
    close = df["close"]
    df = df.copy()
    df["rsi_14"] = ta.rsi(close, length=14)
    macd = ta.macd(close)
    if macd is not None and not macd.empty:
        df = pd.concat([df, macd], axis=1)
    bb = ta.bbands(close, length=20)
    if bb is not None and not bb.empty:
        df = pd.concat([df, bb], axis=1)
    return df


def dataframe_to_prompt_slice(df: pd.DataFrame, last_rows: int = 20) -> str:
    """将最近 N 根 K 线 + 指标格式化为文本供 AI 阅读。"""
    tail = df.tail(last_rows)
    cols = [c for c in tail.columns if c not in ("timestamp",)]
    return tail[cols].to_string(max_rows=last_rows)
