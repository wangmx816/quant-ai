#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plot candlestick chart with RSI, MACD, Bollinger Bands, and ATR subplots."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

UP_COLOR = "#e53935"
DOWN_COLOR = "#00897b"


def load_technical_csv(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, encoding="utf-8-sig")
    frame["trade_date"] = pd.to_datetime(frame["trade_date"])
    numeric_cols = [
        "open",
        "high",
        "low",
        "close",
        "volume",
        "rsi_14",
        "macd_dif",
        "macd_dea",
        "macd_hist",
        "bb_mid",
        "bb_upper",
        "bb_lower",
        "atr_14",
    ]
    for col in numeric_cols:
        if col in frame.columns:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    return frame.sort_values("trade_date").reset_index(drop=True)


def plot_candles(ax, frame: pd.DataFrame) -> None:
    dates = pd.to_datetime(frame["trade_date"])
    x = mdates.date2num(dates)
    if len(x) > 1:
        width = max(0.4, 0.6 * (x[1] - x[0]))
    else:
        width = 0.6

    for xi, row in zip(x, frame.itertuples(index=False)):
        open_px = row.open
        high_px = row.high
        low_px = row.low
        close_px = row.close
        color = UP_COLOR if close_px >= open_px else DOWN_COLOR
        ax.plot([xi, xi], [low_px, high_px], color=color, linewidth=0.9, solid_capstyle="round")
        body_bottom = min(open_px, close_px)
        body_height = max(abs(close_px - open_px), 0.02)
        ax.add_patch(
            Rectangle(
                (xi - width / 2, body_bottom),
                width,
                body_height,
                facecolor=color,
                edgecolor=color,
                linewidth=0.8,
            )
        )

    ax.xaxis_date()
    ax.set_ylabel("价格 (HKD)")
    ax.grid(True, linestyle="--", alpha=0.25)


def plot_rsi(ax, frame: pd.DataFrame) -> None:
    ax.plot(frame["trade_date"], frame["rsi_14"], color="#3949ab", linewidth=1.2, label="RSI(14)")
    ax.axhline(70, color="#ef5350", linestyle="--", linewidth=0.8, alpha=0.8)
    ax.axhline(30, color="#43a047", linestyle="--", linewidth=0.8, alpha=0.8)
    ax.axhline(50, color="#9e9e9e", linestyle=":", linewidth=0.8, alpha=0.8)
    ax.set_ylim(0, 100)
    ax.set_ylabel("RSI")
    ax.grid(True, linestyle="--", alpha=0.25)


def plot_macd(ax, frame: pd.DataFrame) -> None:
    ax.plot(frame["trade_date"], frame["macd_dif"], color="#1e88e5", linewidth=1.0, label="DIF")
    ax.plot(frame["trade_date"], frame["macd_dea"], color="#fb8c00", linewidth=1.0, label="DEA")
    colors = [UP_COLOR if value >= 0 else DOWN_COLOR for value in frame["macd_hist"].fillna(0)]
    ax.bar(frame["trade_date"], frame["macd_hist"], color=colors, width=0.8, alpha=0.55, label="MACD柱")
    ax.axhline(0, color="#757575", linewidth=0.8)
    ax.set_ylabel("MACD")
    ax.legend(loc="upper left", fontsize=8, ncol=3)
    ax.grid(True, linestyle="--", alpha=0.25)


def plot_bollinger(ax, frame: pd.DataFrame) -> None:
    ax.plot(frame["trade_date"], frame["close"], color="#212121", linewidth=1.0, label="收盘")
    ax.plot(frame["trade_date"], frame["bb_mid"], color="#3949ab", linewidth=1.0, label="中轨")
    ax.plot(frame["trade_date"], frame["bb_upper"], color="#ef5350", linewidth=0.9, linestyle="--", label="上轨")
    ax.plot(frame["trade_date"], frame["bb_lower"], color="#43a047", linewidth=0.9, linestyle="--", label="下轨")
    ax.fill_between(
        frame["trade_date"],
        frame["bb_lower"],
        frame["bb_upper"],
        color="#90caf9",
        alpha=0.15,
    )
    ax.set_ylabel("布林带")
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    ax.grid(True, linestyle="--", alpha=0.25)


def plot_atr(ax, frame: pd.DataFrame) -> None:
    ax.plot(frame["trade_date"], frame["atr_14"], color="#6a1b9a", linewidth=1.2, label="ATR(14)")
    ax.set_ylabel("ATR")
    ax.grid(True, linestyle="--", alpha=0.25)


def plot_technical_chart(frame: pd.DataFrame, output_path: Path, title: str) -> Path:
    indicator_ready = frame.dropna(
        subset=["rsi_14", "macd_dif", "bb_mid", "atr_14"],
        how="any",
    )
    if indicator_ready.empty:
        raise ValueError("Not enough data to plot indicators")

    fig, axes = plt.subplots(
        5,
        1,
        figsize=(14, 12),
        sharex=True,
        gridspec_kw={"height_ratios": [3.0, 1.0, 1.0, 1.0, 1.0], "hspace": 0.05},
    )

    plot_candles(axes[0], frame)
    plot_rsi(axes[1], indicator_ready)
    plot_macd(axes[2], indicator_ready)
    plot_bollinger(axes[3], indicator_ready)
    plot_atr(axes[4], indicator_ready)

    start = frame["trade_date"].min().strftime("%Y-%m-%d")
    end = frame["trade_date"].max().strftime("%Y-%m-%d")
    fig.suptitle(f"{title}\n{start} ~ {end}", fontsize=14, fontweight="bold")
    axes[-1].xaxis.set_major_locator(mdates.AutoDateLocator(minticks=6, maxticks=10))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    plt.setp(axes[-1].xaxis.get_majorticklabels(), rotation=0, ha="center")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot K-line and technical indicator subplots")
    parser.add_argument(
        "--input",
        default="data/stocks/smic/technical_20250707_20260703.csv",
        help="Technical indicators CSV path",
    )
    parser.add_argument(
        "--output",
        default="data/stocks/smic/charts/smic_hk_technical.png",
        help="Output PNG path",
    )
    parser.add_argument("--title", default="中芯国际 (0981.HK) 港股技术分析")
    args = parser.parse_args()

    frame = load_technical_csv(Path(args.input))
    title = args.title
    if "name_zh" in frame.columns and frame["name_zh"].notna().any():
        name = frame["name_zh"].iloc[0]
        symbol = frame["symbol"].iloc[0] if "symbol" in frame.columns else ""
        title = f"{name} ({symbol}.HK) 港股技术分析"

    output = plot_technical_chart(frame, Path(args.output), title)
    print(f"chart: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
