#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scaffold notebooks/smic_hk_technical_analysis.ipynb from spec."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = ROOT / "notebooks" / "smic_hk_technical_analysis.ipynb"


def md(source: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "source": source.splitlines(keepends=True), "outputs": [], "execution_count": None}


CELLS = [
    md("""# 中芯国际港股技术分析 — 取数与指标计算全过程

**标的**：中芯国际 (0981.HK) · **市场**：港股 · **复权**：前复权 (qfq)

| 指标 | 作用 |
|------|------|
| **RSI(14)** | 衡量涨跌动能强弱 |
| **MACD(12,26,9)** | 趋势方向与动量变化 |
| **布林带(20,2)** | 价格相对均值偏离与波动结构 |
| **ATR(14)** | 典型日波动幅度（不设方向） |

> **声明**：以下指标均为滞后性描述，仅供学习研究，不构成投资建议。

**Spec 版本**：`stock-technical-notebook` v1.0.0 · 关联 `specs/stock-data-fetch.spec.yaml`
"""),
    md("""## 目录

1. [环境与参数](#1-环境与参数)
2. [数据获取](#2-数据获取)
3. [中间变量](#3-中间变量)
4. [RSI 分步计算](#4-rsi-分步计算)
5. [MACD 分步计算](#5-macd-分步计算)
6. [布林带分步计算](#6-布林带分步计算)
7. [ATR 分步计算](#7-atr-分步计算)
8. [汇总与一致性校验](#8-汇总与一致性校验)
9. [综合可视化](#9-综合可视化)
10. [导出与验收](#10-导出与验收)
"""),
    code("""# 1. 环境与参数
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path.cwd()
if not (ROOT / "scripts" / "stock_fetch").exists():
    ROOT = ROOT.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.stock_fetch.indicators import (
    compute_atr,
    compute_bollinger,
    compute_macd,
    compute_rsi,
    compute_technical_indicators,
    _wilder_ema,
)
from scripts.stock_fetch.sources import fetch_hk_daily, to_daily_quotes_schema
from scripts.plot_stock_technical import plot_technical_chart

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

print(f"Python: {sys.version.split()[0]}")
print(f"pandas: {pd.__version__} | numpy: {np.__version__}")
print(f"项目根目录: {ROOT}")
"""),
    code("""PARAMS = {
    "security_id": "smic",
    "market": "HK",
    "symbol": "0981",
    "name_zh": "中芯国际",
    "currency": "HKD",
    "adjust": "qfq",
    "lookback_days": 365,
    "use_cached_data": True,
    "cached_quotes_path": "data/stocks/smic/daily_quotes_20250707_20260703.csv",
    "cached_technical_path": "data/stocks/smic/technical_20250707_20260703.csv",
    "indicator_params": {
        "rsi": {"period": 14},
        "macd": {"fast": 12, "slow": 26, "signal": 9},
        "bollinger": {"period": 20, "std_dev": 2.0},
        "atr": {"period": 14},
    },
    "output": {
        "chart_path": "data/stocks/smic/charts/smic_hk_technical_notebook.png",
        "export_csv": "data/stocks/smic/technical_notebook_export.csv",
    },
}

import json
from IPython.display import display
display(json.dumps(PARAMS, ensure_ascii=False, indent=2))
"""),
    code("""import yaml

spec_nb = yaml.safe_load(open(ROOT / "specs/stock-technical-notebook.spec.yaml", encoding="utf-8"))
spec_fetch = yaml.safe_load(open(ROOT / "specs/stock-data-fetch.spec.yaml", encoding="utf-8"))

quotes_path = ROOT / PARAMS["cached_quotes_path"]
technical_path = ROOT / PARAMS["cached_technical_path"]
chart_path = ROOT / PARAMS["output"]["chart_path"]
export_path = ROOT / PARAMS["output"]["export_csv"]

print("notebook spec:", spec_nb["spec"]["id"], spec_nb["spec"]["version"])
print("fetch spec:", spec_fetch["spec"]["id"], spec_fetch["spec"]["version"])
print("quotes_path:", quotes_path)
print("chart_path:", chart_path)
"""),
    md("""## 2. 数据获取

- **数据源优先级**：akshare → tencent_finance（港股 fallback）
- **OHLCV**：Open / High / Low / Close / Volume
- **前复权 qfq**：消除分红送股对价格序列的跳跃，便于技术指标计算
"""),
    code("""from datetime import datetime, timedelta

if PARAMS["use_cached_data"] and quotes_path.exists():
    quotes = pd.read_csv(quotes_path, encoding="utf-8-sig")
    quotes["trade_date"] = pd.to_datetime(quotes["trade_date"])
    data_source = quotes["data_source"].iloc[0] if "data_source" in quotes.columns else "cached_csv"
    print(f"已加载本地缓存: {quotes_path.name}")
else:
    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=PARAMS["lookback_days"] + 120)).strftime("%Y%m%d")
    raw, data_source = fetch_hk_daily(PARAMS["symbol"], start_date, end_date, adjust=PARAMS["adjust"])
    quotes = to_daily_quotes_schema(
        raw,
        security_id=PARAMS["security_id"],
        symbol=PARAMS["symbol"],
        name_zh=PARAMS["name_zh"],
        adjust_type=PARAMS["adjust"],
        currency=PARAMS["currency"],
        data_source=data_source,
    )
    print(f"在线取数完成，数据源: {data_source}")

quotes = quotes.sort_values("trade_date").reset_index(drop=True)
print(f"行数: {len(quotes)}")
print(f"日期: {quotes['trade_date'].min().date()} ~ {quotes['trade_date'].max().date()}")
print(f"数据源: {data_source}")
display(quotes.head())
"""),
    code("""display(quotes[["open", "high", "low", "close", "volume"]].describe().round(4))

fig, ax = plt.subplots(figsize=(12, 3))
ax.plot(quotes["trade_date"], quotes["close"], color="#212121", linewidth=1)
ax.set_title(f"{PARAMS['name_zh']} ({PARAMS['symbol']}.HK) 收盘价预览")
ax.set_ylabel("HKD")
ax.grid(True, linestyle="--", alpha=0.3)
plt.tight_layout()
plt.show()
"""),
    md("""## 3. 中间变量

以下展示计算用的关键中间列，便于理解指标而非黑盒输出。
"""),
    code("""work = quotes.copy()
work["close"] = work["close"].astype(float)
work["high"] = work["high"].astype(float)
work["low"] = work["low"].astype(float)
work["delta"] = work["close"].diff()

display(work[["trade_date", "close", "high", "low", "delta"]].tail(10).round(4))
"""),
    md("""## 4. RSI 分步计算

**Wilder 法（period=14）**：

1. $\\Delta_t = Close_t - Close_{t-1}$
2. $Gain_t = \\max(\\Delta_t, 0)$，$Loss_t = \\max(-\\Delta_t, 0)$
3. 对 Gain/Loss 做 Wilder 平滑
4. $RS = \\overline{Gain} / \\overline{Loss}$
5. $RSI = 100 - \\frac{100}{1 + RS}$

参考线：70 超买 · 30 超卖
"""),
    code("""rsi_period = PARAMS["indicator_params"]["rsi"]["period"]
work["gain"] = work["delta"].clip(lower=0)
work["loss"] = (-work["delta"]).clip(lower=0)

display(work[["trade_date", "delta", "gain", "loss"]].tail(10).round(4))
"""),
    code("""work["avg_gain"] = _wilder_ema(work["gain"], rsi_period)
work["avg_loss"] = _wilder_ema(work["loss"], rsi_period)
work["rs"] = work["avg_gain"] / work["avg_loss"].replace(0, np.nan)
work["rsi_14"] = compute_rsi(work["close"], period=rsi_period)

latest_rsi = work["rsi_14"].dropna().iloc[-1]
display(work[["trade_date", "avg_gain", "avg_loss", "rs", "rsi_14"]].tail(10).round(4))
print(f"最新 RSI(14) = {latest_rsi:.2f}")
"""),
    code("""fig, ax = plt.subplots(figsize=(12, 3))
valid = work.dropna(subset=["rsi_14"])
ax.plot(valid["trade_date"], valid["rsi_14"], color="#3949ab", linewidth=1.2)
ax.axhline(70, color="#ef5350", linestyle="--", alpha=0.8)
ax.axhline(30, color="#43a047", linestyle="--", alpha=0.8)
ax.axhline(50, color="#9e9e9e", linestyle=":", alpha=0.8)
ax.set_ylim(0, 100)
ax.set_title("RSI(14)")
ax.grid(True, linestyle="--", alpha=0.3)
plt.tight_layout()
plt.show()
"""),
    md("""## 5. MACD 分步计算

- **DIF** = EMA(12) − EMA(26)
- **DEA** = EMA(DIF, 9)
- **MACD柱** = 2 × (DIF − DEA)
"""),
    code("""macd_cfg = PARAMS["indicator_params"]["macd"]
work["ema_fast"] = work["close"].ewm(span=macd_cfg["fast"], adjust=False).mean()
work["ema_slow"] = work["close"].ewm(span=macd_cfg["slow"], adjust=False).mean()

display(work[["trade_date", "close", "ema_fast", "ema_slow"]].tail(5).round(4))
"""),
    code("""dif, dea, hist = compute_macd(
    work["close"],
    fast=macd_cfg["fast"],
    slow=macd_cfg["slow"],
    signal=macd_cfg["signal"],
)
work["macd_dif"] = dif
work["macd_dea"] = dea
work["macd_hist"] = hist

latest = work.dropna(subset=["macd_dif", "macd_dea"]).iloc[-1]
signal_text = "金叉 (DIF > DEA)" if latest["macd_dif"] > latest["macd_dea"] else "死叉 (DIF < DEA)"
display(work[["trade_date", "macd_dif", "macd_dea", "macd_hist"]].tail(10).round(4))
print(f"最新状态: {signal_text}")
"""),
    code("""fig, ax = plt.subplots(figsize=(12, 3))
valid = work.dropna(subset=["macd_dif"])
ax.plot(valid["trade_date"], valid["macd_dif"], label="DIF", color="#1e88e5")
ax.plot(valid["trade_date"], valid["macd_dea"], label="DEA", color="#fb8c00")
colors = ["#e53935" if v >= 0 else "#00897b" for v in valid["macd_hist"].fillna(0)]
ax.bar(valid["trade_date"], valid["macd_hist"], color=colors, alpha=0.55, width=0.8, label="MACD柱")
ax.axhline(0, color="#757575", linewidth=0.8)
ax.legend(loc="upper left", fontsize=8)
ax.set_title("MACD(12,26,9)")
ax.grid(True, linestyle="--", alpha=0.3)
plt.tight_layout()
plt.show()
"""),
    md("""## 6. 布林带分步计算

- **中轨** = SMA(20)
- **上轨** = 中轨 + 2σ
- **下轨** = 中轨 − 2σ
- **带宽** = (上轨 − 下轨) / 中轨
"""),
    code("""bb_cfg = PARAMS["indicator_params"]["bollinger"]
bb_mid, bb_upper, bb_lower = compute_bollinger(
    work["close"],
    period=bb_cfg["period"],
    std_dev=bb_cfg["std_dev"],
)
work["bb_mid"] = bb_mid
work["bb_upper"] = bb_upper
work["bb_lower"] = bb_lower
work["bb_width"] = (bb_upper - bb_lower) / bb_mid

display(work[["trade_date", "close", "bb_mid", "bb_upper", "bb_lower", "bb_width"]].tail(10).round(4))
"""),
    code("""fig, ax = plt.subplots(figsize=(12, 3))
valid = work.dropna(subset=["bb_mid"])
ax.plot(valid["trade_date"], valid["close"], color="#212121", label="收盘")
ax.plot(valid["trade_date"], valid["bb_mid"], color="#3949ab", label="中轨")
ax.plot(valid["trade_date"], valid["bb_upper"], color="#ef5350", linestyle="--", label="上轨")
ax.plot(valid["trade_date"], valid["bb_lower"], color="#43a047", linestyle="--", label="下轨")
ax.fill_between(valid["trade_date"], valid["bb_lower"], valid["bb_upper"], color="#90caf9", alpha=0.15)
ax.legend(loc="upper left", fontsize=8)
ax.set_title("布林带(20,2)")
ax.grid(True, linestyle="--", alpha=0.3)
plt.tight_layout()
plt.show()
"""),
    md("""## 7. ATR 分步计算

- $TR_t = \\max(H_t - L_t, |H_t - C_{t-1}|, |L_t - C_{t-1}|)$
- $ATR = \\text{Wilder平滑}(TR, 14)$
"""),
    code("""atr_period = PARAMS["indicator_params"]["atr"]["period"]
work["prev_close"] = work["close"].shift(1)
work["tr"] = pd.concat(
    [
        work["high"] - work["low"],
        (work["high"] - work["prev_close"]).abs(),
        (work["low"] - work["prev_close"]).abs(),
    ],
    axis=1,
).max(axis=1)

display(work[["trade_date", "high", "low", "prev_close", "tr"]].tail(10).round(4))
"""),
    code("""work["atr_14"] = compute_atr(work["high"], work["low"], work["close"], period=atr_period)
latest_atr = work["atr_14"].dropna().iloc[-1]

display(work[["trade_date", "tr", "atr_14"]].tail(10).round(4))
print(f"最新 ATR(14) = {latest_atr:.2f} HKD")
"""),
    code("""fig, ax = plt.subplots(figsize=(12, 3))
valid = work.dropna(subset=["atr_14"])
ax.plot(valid["trade_date"], valid["atr_14"], color="#6a1b9a", linewidth=1.2)
ax.set_title("ATR(14)")
ax.set_ylabel("HKD")
ax.grid(True, linestyle="--", alpha=0.3)
plt.tight_layout()
plt.show()
"""),
    md("""## 8. 汇总与一致性校验

调用 `compute_technical_indicators` 合并宽表，并与分步结果交叉验证。
"""),
    code("""technical = compute_technical_indicators(quotes, params=PARAMS["indicator_params"])
display(technical.tail(10)[[
    "trade_date", "close", "rsi_14", "macd_dif", "macd_dea", "macd_hist",
    "bb_mid", "bb_upper", "bb_lower", "atr_14", "bb_width",
]].round(4))

# 分步 vs 合并一致性
merged = technical.set_index("trade_date")
stepped = work.set_index("trade_date")
for col in ["rsi_14", "macd_dif", "bb_mid", "atr_14"]:
    diff = (merged[col] - stepped[col]).abs().max()
    print(f"{col} max abs diff = {diff:.2e}")
"""),
    code("""# 与 pipeline CSV 对比（可选）
if PARAMS["use_cached_data"] and technical_path.exists():
    cached = pd.read_csv(technical_path, encoding="utf-8-sig")
    cached["trade_date"] = pd.to_datetime(cached["trade_date"])
    compare_cols = ["rsi_14", "macd_dif", "macd_dea", "bb_mid", "atr_14"]
    m = technical.merge(cached[compare_cols + ["trade_date"]], on="trade_date", suffixes=("_nb", "_pipe"))
    for col in compare_cols:
        diff = (m[f"{col}_nb"] - m[f"{col}_pipe"]).abs().max()
        print(f"vs pipeline {col}: max diff = {diff:.2e}")
else:
    print("跳过 pipeline 对比（无缓存文件）")
"""),
    code("""latest = technical.iloc[-1]
summary = pd.DataFrame([{
    "trade_date": latest["trade_date"],
    "close": latest["close"],
    "rsi_14": latest["rsi_14"],
    "macd_dif": latest["macd_dif"],
    "macd_dea": latest["macd_dea"],
    "macd_hist": latest["macd_hist"],
    "bb_mid": latest["bb_mid"],
    "bb_upper": latest["bb_upper"],
    "bb_lower": latest["bb_lower"],
    "atr_14": latest["atr_14"],
}])
display(summary.round(4))

rsi = latest["rsi_14"]
print("—" * 40)
if rsi > 70:
    rsi_note = "RSI 处于超买区，动能偏强"
elif rsi < 30:
    rsi_note = "RSI 处于超卖区，动能偏弱"
else:
    rsi_note = "RSI 处于中性区，多空动能大致均衡"
macd_note = "MACD 金叉，趋势偏多" if latest["macd_dif"] > latest["macd_dea"] else "MACD 死叉，趋势偏空"
bb_note = "收盘价高于中轨" if latest["close"] > latest["bb_mid"] else "收盘价低于中轨"
print(rsi_note)
print(macd_note)
print(bb_note)
print(f"ATR(14) = {latest['atr_14']:.2f} HKD，典型日波动参考")
"""),
    md("""## 9. 综合可视化

五层布局：K 线 + RSI / MACD / 布林带 / ATR（红涨绿跌，与 `plot_stock_technical.py` 一致）
"""),
    code("""chart_path.parent.mkdir(parents=True, exist_ok=True)
title = f"{PARAMS['name_zh']} ({PARAMS['symbol']}.HK) 港股技术分析"
saved = plot_technical_chart(technical, chart_path, title)
print(f"已保存: {saved}")

from IPython.display import Image, display
display(Image(filename=str(saved)))
"""),
    md("""## 10. 导出与验收
"""),
    code("""export_path.parent.mkdir(parents=True, exist_ok=True)
technical.to_csv(export_path, index=False, encoding="utf-8-sig")
print(f"已导出: {export_path}")
"""),
    code("""checks = []

def add_check(name, passed, message=""):
    checks.append({"check_name": name, "passed": passed, "message": message})

add_check("quotes_row_count", len(quotes) >= 200, f"rows={len(quotes)}")
add_check("no_duplicate_dates", not quotes["trade_date"].duplicated().any())
add_check("indicators_not_all_nan", technical[["rsi_14", "macd_dif", "bb_mid", "atr_14"]].notna().any().all())

step_diff = (technical.set_index("trade_date")["rsi_14"] - work.set_index("trade_date")["rsi_14"]).abs().max()
add_check("step_vs_merge_consistency", step_diff < 1e-6, f"rsi max diff={step_diff:.2e}")
add_check("chart_file_exists", chart_path.exists(), str(chart_path))

report = pd.DataFrame(checks)
display(report)
if report["passed"].all():
    print("[PASS] 全部验收通过")
else:
    print("[FAIL] 存在未通过项")
"""),
    md("""---

## 附录

- **Skill**：`.cursor/skills/stock-data-fetcher/`
- **指标说明**：`.cursor/skills/stock-data-fetcher/technical-indicators.md`
- **取数 Spec**：`specs/stock-data-fetch.spec.yaml`
- **Notebook Spec**：`specs/stock-technical-notebook.spec.yaml`

> 数据来源：腾讯财经 / akshare · 仅供研究学习，不构成投资建议。
"""),
]


def main() -> None:
    NOTEBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "pygments_lexer": "ipython3",
            },
        },
        "cells": CELLS,
    }
    NOTEBOOK_PATH.write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"created: {NOTEBOOK_PATH} ({len(CELLS)} cells)")


if __name__ == "__main__":
    main()
