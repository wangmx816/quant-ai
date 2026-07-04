#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI for spec-driven stock data fetch."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.stock_fetch.pipeline import run_fetch  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch stock data per specs/stock-data-fetch.spec.yaml")
    parser.add_argument("--spec", default="specs/stock-data-fetch.spec.yaml")
    parser.add_argument("--securities", default="smic", help="Comma-separated security ids")
    parser.add_argument("--market", default="HK", choices=["HK", "A"])
    parser.add_argument(
        "--domains",
        default="daily_quotes,technical_indicators",
        help="Comma-separated domains",
    )
    parser.add_argument("--lookback-days", type=int, default=365)
    parser.add_argument("--adjust", default="qfq", choices=["qfq", "hfq", "none"])
    parser.add_argument("--root", default=None, help="Override STOCK_DATA_ROOT")
    args = parser.parse_args()

    security_ids = [item.strip() for item in args.securities.split(",") if item.strip()]
    domains = [item.strip() for item in args.domains.split(",") if item.strip()]

    manifest = run_fetch(
        spec_path=args.spec,
        security_ids=security_ids,
        market=args.market,
        lookback_days=args.lookback_days,
        adjust=args.adjust,
        domains=domains,
        root_dir=args.root,
    )

    print(f"run_id: {manifest['run_id']}")
    print(f"manifest: {manifest['manifest_path']}")
    for key, path in manifest.get("outputs", {}).items():
        print(f"{key}: {path}")
    if manifest.get("errors"):
        print("errors:")
        for err in manifest["errors"]:
            print(f"  - {err}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
