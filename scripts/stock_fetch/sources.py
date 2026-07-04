#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Market data sources: akshare (primary) and Tencent Finance (HK fallback)."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Literal

import pandas as pd
import requests

AdjustType = Literal["qfq", "hfq", "none"]

RETRY_BACKOFF = (2, 5, 10)


def _retry_call(fn, label: str):
    last_error = None
    for attempt, wait in enumerate(RETRY_BACKOFF, start=1):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt == len(RETRY_BACKOFF):
                break
            time.sleep(wait)
    raise RuntimeError(f"{label} failed after retries: {last_error}") from last_error


def _normalize_hk_symbol(symbol: str) -> str:
    digits = "".join(ch for ch in str(symbol) if ch.isdigit())
    return digits.zfill(5)


def fetch_hk_daily_tencent(
    symbol: str,
    adjust: AdjustType = "qfq",
    bars: int = 800,
) -> pd.DataFrame:
    """Fetch HK daily OHLCV from Tencent Finance."""

    hk_symbol = _normalize_hk_symbol(symbol)
    adjust_map = {"qfq": "qfq", "hfq": "hfq", "none": ""}
    adjust_token = adjust_map[adjust]

    def _call():
        param = f"hk{hk_symbol},day,,,{bars},{adjust_token}" if adjust_token else f"hk{hk_symbol},day,,,{bars}"
        url = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
        response = requests.get(
            url,
            params={"param": param},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        key = f"hk{hk_symbol}"
        rows = payload.get("data", {}).get(key, {}).get("day") or []
        if not rows:
            raise ValueError(f"Tencent returned no rows for {key}")
        frame = pd.DataFrame(rows, columns=["date", "open", "close", "high", "low", "volume"])
        for col in ["open", "close", "high", "low", "volume"]:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
        frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
        frame = frame.dropna(subset=["date", "close"]).sort_values("date")
        return frame.reset_index(drop=True)

    return _retry_call(_call, f"tencent_hk({hk_symbol})")


def fetch_hk_daily_akshare(
    symbol: str,
    start_date: str,
    end_date: str,
    adjust: AdjustType = "qfq",
) -> pd.DataFrame:
    import akshare as ak

    adjust_arg = {"qfq": "qfq", "hfq": "hfq", "none": ""}[adjust]
    hk_symbol = _normalize_hk_symbol(symbol).lstrip("0") or "0"
    if len(hk_symbol) < 4:
        hk_symbol = hk_symbol.zfill(4)

    def _call():
        raw = ak.stock_hk_hist(
            symbol=hk_symbol,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust=adjust_arg,
        )
        if raw is None or raw.empty:
            raise ValueError("akshare returned empty HK history")
        frame = pd.DataFrame(
            {
                "date": pd.to_datetime(raw["日期"], errors="coerce"),
                "open": pd.to_numeric(raw["开盘"], errors="coerce"),
                "high": pd.to_numeric(raw["最高"], errors="coerce"),
                "low": pd.to_numeric(raw["最低"], errors="coerce"),
                "close": pd.to_numeric(raw["收盘"], errors="coerce"),
                "volume": pd.to_numeric(raw["成交量"], errors="coerce"),
                "amount": pd.to_numeric(raw["成交额"], errors="coerce"),
                "pct_change": pd.to_numeric(raw["涨跌幅"], errors="coerce"),
            }
        )
        return frame.dropna(subset=["date", "close"]).sort_values("date").reset_index(drop=True)

    return _retry_call(_call, f"akshare_hk({hk_symbol})")


def fetch_hk_daily(
    symbol: str,
    start_date: str,
    end_date: str,
    adjust: AdjustType = "qfq",
) -> tuple[pd.DataFrame, str]:
    """Fetch HK daily quotes; fall back to Tencent if akshare fails."""

    try:
        frame = fetch_hk_daily_akshare(symbol, start_date, end_date, adjust)
        source = "akshare"
    except Exception:
        frame = fetch_hk_daily_tencent(symbol, adjust=adjust)
        source = "tencent_finance"

    start_ts = pd.to_datetime(start_date, format="%Y%m%d", errors="coerce")
    end_ts = pd.to_datetime(end_date, format="%Y%m%d", errors="coerce")
    if pd.notna(start_ts):
        frame = frame[frame["date"] >= start_ts]
    if pd.notna(end_ts):
        frame = frame[frame["date"] <= end_ts]
    return frame.reset_index(drop=True), source


def to_daily_quotes_schema(
    frame: pd.DataFrame,
    security_id: str,
    symbol: str,
    name_zh: str,
    adjust_type: AdjustType,
    currency: str,
    data_source: str,
) -> pd.DataFrame:
    fetched_at = datetime.now().isoformat(timespec="seconds")
    output = pd.DataFrame(
        {
            "security_id": security_id,
            "symbol": symbol,
            "name_zh": name_zh,
            "trade_date": frame["date"].dt.date,
            "open": frame["open"],
            "high": frame["high"],
            "low": frame["low"],
            "close": frame["close"],
            "volume": frame["volume"],
            "amount": frame.get("amount"),
            "pct_change": frame.get("pct_change"),
            "currency": currency,
            "adjust_type": adjust_type,
            "data_source": data_source,
            "fetched_at": fetched_at,
        }
    )
    return output
