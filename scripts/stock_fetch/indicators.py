#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Technical indicators: RSI, MACD, Bollinger Bands, ATR."""

from __future__ import annotations

import pandas as pd


def _wilder_ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = _wilder_ema(gain, period)
    avg_loss = _wilder_ema(loss, period)
    rs = avg_gain / avg_loss.replace(0, pd.NA)
    return 100 - (100 / (1 + rs))


def compute_macd(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    dif = ema_fast - ema_slow
    dea = dif.ewm(span=signal, adjust=False).mean()
    hist = 2 * (dif - dea)
    return dif, dea, hist


def compute_bollinger(
    close: pd.Series,
    period: int = 20,
    std_dev: float = 2.0,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    mid = close.rolling(window=period, min_periods=period).mean()
    std = close.rolling(window=period, min_periods=period).std()
    upper = mid + std_dev * std
    lower = mid - std_dev * std
    return mid, upper, lower


def compute_atr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14,
) -> pd.Series:
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return _wilder_ema(tr, period)


def compute_technical_indicators(
    quotes: pd.DataFrame,
    params: dict | None = None,
) -> pd.DataFrame:
    params = params or {}
    rsi_period = params.get("rsi", {}).get("period", 14)
    macd_cfg = params.get("macd", {"fast": 12, "slow": 26, "signal": 9})
    bb_cfg = params.get("bollinger", {"period": 20, "std_dev": 2})
    atr_period = params.get("atr", {}).get("period", 14)

    frame = quotes.sort_values("trade_date").copy()
    close = frame["close"].astype(float)
    high = frame["high"].astype(float)
    low = frame["low"].astype(float)

    dif, dea, hist = compute_macd(
        close,
        fast=macd_cfg.get("fast", 12),
        slow=macd_cfg.get("slow", 26),
        signal=macd_cfg.get("signal", 9),
    )
    bb_mid, bb_upper, bb_lower = compute_bollinger(
        close,
        period=bb_cfg.get("period", 20),
        std_dev=bb_cfg.get("std_dev", 2),
    )

    frame["rsi_14"] = compute_rsi(close, period=rsi_period)
    frame["macd_dif"] = dif
    frame["macd_dea"] = dea
    frame["macd_hist"] = hist
    frame["bb_mid"] = bb_mid
    frame["bb_upper"] = bb_upper
    frame["bb_lower"] = bb_lower
    frame["atr_14"] = compute_atr(high, low, close, period=atr_period)
    frame["bb_width"] = (frame["bb_upper"] - frame["bb_lower"]) / frame["bb_mid"]
    return frame
