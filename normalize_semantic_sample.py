#!/usr/bin/env python3
"""Normalize semantic sample taxonomy into stable buckets."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

INPUT_CSV = Path("strategy_semantic_catalog_sample.csv")
OUTPUT_CSV = Path("strategy_semantic_catalog_sample_normalized.csv")

ARCHETYPE_MAP = {
    "fvg_htf_retracement": "fvg_htf_retracement",
    "fvg_fib_ote_retracement": "fvg_fib_retracement",
    "liquidity_sweep_fib_retracement": "liquidity_sweep_reversal",
    "liquidity_sweep_fvg_reversal": "liquidity_sweep_fvg_reversal",
    "liquidity_zone_fvg_reversion": "liquidity_sweep_fvg_reversal",
    "donchian_breakout_trend": "donchian_breakout_trend",
    "session_range_breakout": "session_range_breakout",
    "session_liquidity_sweep": "session_range_breakout",
    "session_liquidity_fvg": "session_range_breakout",
    "trend_filter_pullback": "trend_pullback",
    "trend_continuation_breakout": "trend_continuation_breakout",
    "indicator_combo_trend_following": "indicator_combo_trend",
    "indicator_trailing_trend": "indicator_combo_trend",
    "volume_trend_continuation": "volume_trend_continuation",
    "market_structure_breakout": "market_structure_breakout",
    "support_resistance_reversal": "support_resistance_reversal",
    "elliott_wave_trend": "elliott_wave_trend",
    "volatility_breakout_trend": "volatility_breakout_trend",
    "key_level_rejection": "support_resistance_reversal",
    "ema_inversion_reversal": "support_resistance_reversal",
}

ALLOWED_MARKET_REGIME = {"trend", "breakout", "reversal", "range", "hybrid", "unknown"}
ALLOWED_TIMEFRAME_USAGE = {"single_tf", "mtf", "session_driven", "unknown"}
ALLOWED_VOLUME_USAGE = {"required", "supporting", "none", "unknown"}
ALLOWED_LONG_SHORT_MODE = {"both", "long_only", "short_only", "unknown"}


def normalize_value(value: str, allowed: set[str], default: str = "unknown") -> str:
    text = str(value).strip() if pd.notna(value) else ""
    return text if text in allowed else default


def normalize_archetype(value: str) -> str:
    text = str(value).strip() if pd.notna(value) else ""
    return ARCHETYPE_MAP.get(text, "other")


def main() -> None:
    df = pd.read_csv(INPUT_CSV)
    df["normalized_archetype"] = df["strategy_archetype"].apply(normalize_archetype)
    df["normalized_market_regime"] = df["market_regime"].apply(lambda value: normalize_value(value, ALLOWED_MARKET_REGIME))
    df["normalized_timeframe_usage"] = df["timeframe_usage"].apply(lambda value: normalize_value(value, ALLOWED_TIMEFRAME_USAGE))
    df["normalized_volume_usage"] = df["volume_usage"].apply(lambda value: normalize_value(value, ALLOWED_VOLUME_USAGE))
    df["normalized_long_short_mode"] = df["long_short_mode"].apply(lambda value: normalize_value(value, ALLOWED_LONG_SHORT_MODE))
    df = df.sort_values(by=["normalized_archetype", "script_id"], na_position="last").reset_index(drop=True)
    df.to_csv(OUTPUT_CSV, index=False, quoting=csv.QUOTE_MINIMAL)
    print(f"wrote {OUTPUT_CSV}")
    print("normalized archetypes:")
    print(df["normalized_archetype"].value_counts().to_string())


if __name__ == "__main__":
    main()
