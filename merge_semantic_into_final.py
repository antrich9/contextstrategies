#!/usr/bin/env python3
"""Merge semantic batch outputs into final_research_catalog.csv."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

FINAL_PATH = Path("final_research_catalog.csv")
SEMANTIC_BATCH_PATH = Path("strategy_semantic_full_batch.csv")
OUTPUT_PATH = Path("final_research_catalog.csv")


def main() -> None:
    final_df = pd.read_csv(FINAL_PATH)
    semantic_df = pd.read_csv(SEMANTIC_BATCH_PATH)

    semantic_df = semantic_df.rename(columns={
        "summary": "semantic_summary",
        "market_regime": "semantic_market_regime",
        "strategy_archetype": "semantic_archetype",
        "bias_logic": "semantic_bias_logic",
        "entry_trigger": "semantic_entry_trigger",
        "confirmation_filters": "semantic_confirmation_filters",
        "stop_loss_logic": "semantic_stop_loss_logic",
        "take_profit_logic": "semantic_take_profit_logic",
        "trailing_logic": "semantic_trailing_logic",
        "position_management": "semantic_position_management",
        "timeframe_usage": "semantic_timeframe_usage",
        "volume_usage": "semantic_volume_usage",
        "long_short_mode": "semantic_long_short_mode",
        "key_indicators": "semantic_key_indicators",
        "risk_model": "semantic_risk_model",
        "suitable_markets": "semantic_suitable_markets",
        "weaknesses": "semantic_weaknesses",
        "confidence": "semantic_confidence",
    })

    semantic_columns = [col for col in semantic_df.columns if col != "script_id"]
    semantic_lookup = semantic_df.set_index("script_id")

    final_df = final_df.set_index("script_id")
    overlap = final_df.index.intersection(semantic_lookup.index)
    for col in semantic_columns:
        final_df.loc[overlap, col] = semantic_lookup.loc[overlap, col]

    final_df = final_df.reset_index()
    final_df.to_csv(OUTPUT_PATH, index=False, quoting=csv.QUOTE_MINIMAL)
    print(f"merged semantic rows into {OUTPUT_PATH}")
    print(f"overlap rows updated: {len(overlap)}")
    print(f"total semantic coverage: {final_df['semantic_summary'].notna().sum()}")


if __name__ == "__main__":
    main()
