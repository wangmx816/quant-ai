#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Orchestrate spec-driven stock data fetch and validation."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from scripts.stock_fetch.indicators import compute_technical_indicators
from scripts.stock_fetch.sources import fetch_hk_daily, to_daily_quotes_schema


def load_spec(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def resolve_securities(
    spec: dict[str, Any],
    security_ids: list[str] | None = None,
    market: str | None = None,
) -> list[dict[str, Any]]:
    rows = spec.get("securities", [])
    if security_ids:
        rows = [row for row in rows if row["id"] in security_ids]
    if market:
        resolved = []
        for row in rows:
            listings = [item for item in row.get("listings", []) if item.get("market") == market]
            if listings:
                item = dict(row)
                item["listing"] = listings[0]
                resolved.append(item)
        rows = resolved
    return rows


def _date_tag(frame: pd.DataFrame, column: str = "trade_date") -> tuple[str, str]:
    dates = pd.to_datetime(frame[column])
    return dates.min().strftime("%Y%m%d"), dates.max().strftime("%Y%m%d")


def validate_quotes(frame: pd.DataFrame, min_rows: int = 200) -> list[str]:
    errors: list[str] = []
    if len(frame) < min_rows:
        errors.append(f"daily_quotes row count {len(frame)} < {min_rows}")
    if frame["trade_date"].duplicated().any():
        errors.append("daily_quotes contains duplicate trade_date")
    if frame[["open", "high", "low", "close"]].isna().any().any():
        errors.append("daily_quotes contains missing OHLC values")
    return errors


def run_fetch(
    spec_path: str | Path,
    security_ids: list[str],
    market: str = "HK",
    lookback_days: int = 365,
    adjust: str = "qfq",
    domains: list[str] | None = None,
    root_dir: str | None = None,
) -> dict[str, Any]:
    spec = load_spec(spec_path)
    domains = domains or ["daily_quotes", "technical_indicators"]
    root = Path(root_dir or os.getenv("STOCK_DATA_ROOT") or spec["storage"]["root_dir"])
    root.mkdir(parents=True, exist_ok=True)
    manifest_dir = root / "_manifest"
    manifest_dir.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now().strftime("%Y%m%dT%H%M%S") + "_" + uuid.uuid4().hex[:8]
    started_at = datetime.now().isoformat(timespec="seconds")
    manifest: dict[str, Any] = {
        "run_id": run_id,
        "spec_version": spec.get("spec", {}).get("version"),
        "started_at": started_at,
        "securities": security_ids,
        "market": market,
        "domains_fetched": [],
        "row_counts": {},
        "errors": [],
        "outputs": {},
        "data_source": {},
    }

    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=lookback_days + 120)).strftime("%Y%m%d")
    ta_params = spec.get("data_domains", {}).get("technical_indicators", {}).get("default_params", {})

    for security in resolve_securities(spec, security_ids, market=market):
        security_id = security["id"]
        listing = security["listing"]
        symbol = listing["symbol"]
        out_dir = root / security_id
        out_dir.mkdir(parents=True, exist_ok=True)

        try:
            raw, source = fetch_hk_daily(symbol, start_date, end_date, adjust=adjust)
            quotes = to_daily_quotes_schema(
                raw,
                security_id=security_id,
                symbol=symbol,
                name_zh=security["name_zh"],
                adjust_type=adjust,
                currency=listing.get("currency", "HKD"),
                data_source=source,
            )
            lookback_start = datetime.now() - timedelta(days=lookback_days)
            quotes = quotes[pd.to_datetime(quotes["trade_date"]) >= lookback_start].reset_index(drop=True)
            manifest["data_source"][security_id] = source

            validation_errors = validate_quotes(quotes, min_rows=min(200, lookback_days // 2))
            manifest["errors"].extend(validation_errors)

            if "daily_quotes" in domains:
                start_tag, end_tag = _date_tag(quotes)
                quotes_path = out_dir / f"daily_quotes_{start_tag}_{end_tag}.csv"
                quotes.to_csv(quotes_path, index=False, encoding="utf-8-sig")
                manifest["domains_fetched"].append("daily_quotes")
                manifest["row_counts"][f"{security_id}.daily_quotes"] = len(quotes)
                manifest["outputs"][f"{security_id}.daily_quotes"] = str(quotes_path)

            if "technical_indicators" in domains:
                technical = compute_technical_indicators(quotes, params=ta_params)
                start_tag, end_tag = _date_tag(technical)
                technical_path = out_dir / f"technical_{start_tag}_{end_tag}.csv"
                technical.to_csv(technical_path, index=False, encoding="utf-8-sig")
                manifest["domains_fetched"].append("technical_indicators")
                manifest["row_counts"][f"{security_id}.technical_indicators"] = len(technical)
                manifest["outputs"][f"{security_id}.technical_indicators"] = str(technical_path)

        except Exception as exc:  # noqa: BLE001
            manifest["errors"].append(f"{security_id}: {exc}")

    manifest["finished_at"] = datetime.now().isoformat(timespec="seconds")
    manifest["domains_fetched"] = sorted(set(manifest["domains_fetched"]))
    manifest_path = manifest_dir / f"{run_id}.json"
    with open(manifest_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
    manifest["manifest_path"] = str(manifest_path)
    return manifest
