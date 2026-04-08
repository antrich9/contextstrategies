#!/usr/bin/env python3
"""Build the merged research catalog from baseline, logic, and semantic sample layers."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

BASE_CATALOG = Path("strategy_catalog.csv")
LOGIC_CATALOG = Path("strategy_logic_catalog.csv")
SEMANTIC_SAMPLE = Path("strategy_semantic_catalog_sample.csv")
SEMANTIC_SAMPLE_NORMALIZED = Path("strategy_semantic_catalog_sample_normalized.csv")
OUTPUT_CSV = Path("final_research_catalog.csv")


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing required file: {path}")
    return pd.read_csv(path)


def main() -> None:
    base_df = load_csv(BASE_CATALOG)
    logic_df = load_csv(LOGIC_CATALOG)
    semantic_df = load_csv(SEMANTIC_SAMPLE)
    semantic_norm_df = load_csv(SEMANTIC_SAMPLE_NORMALIZED)

    semantic_cols = [
        "script_id",
        "summary",
        "market_regime",
        "strategy_archetype",
        "bias_logic",
        "entry_trigger",
        "confirmation_filters",
        "stop_loss_logic",
        "take_profit_logic",
        "trailing_logic",
        "position_management",
        "timeframe_usage",
        "volume_usage",
        "long_short_mode",
        "key_indicators",
        "risk_model",
        "suitable_markets",
        "weaknesses",
        "confidence",
    ]
    semantic_df = semantic_df[semantic_cols].rename(columns={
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

    semantic_norm_df = semantic_norm_df[["script_id", "normalized_archetype"]].rename(columns={
        "normalized_archetype": "semantic_archetype_normalized"
    })

    merged = base_df.merge(
        logic_df.drop(columns=[col for col in ["csv_name", "csv_version", "meta_name", "core_type", "family", "tags", "file_name"] if col in logic_df.columns]),
        on="script_id",
        how="left",
    )
    merged = merged.merge(semantic_df, on="script_id", how="left")
    merged = merged.merge(semantic_norm_df, on="script_id", how="left")

    for col in ["candidate_profile", "suitability_notes", "quality_flags", "duplicate_cluster", "lineage_cluster", "keep_priority"]:
        merged[col] = pd.NA

    ordered_cols = [
        "script_id",
        "file_name",
        "csv_name",
        "csv_version",
        "meta_name",
        "meta_description",
        "meta_script_type",
        "core_type",
        "family",
        "tags",
        "logic_family",
        "bias_model",
        "entry_trigger",
        "confirmation_filters",
        "indicator_set",
        "context_tags",
        "stop_basis",
        "stop_execution_type",
        "stop_position",
        "take_profit_basis",
        "tp_execution_type",
        "trailing_activation",
        "trailing_basis",
        "position_management",
        "timeframe_dependency",
        "session_dependency",
        "volume_dependency",
        "risk_features",
        "setup_summary",
        "semantic_summary",
        "semantic_market_regime",
        "semantic_archetype",
        "semantic_archetype_normalized",
        "semantic_bias_logic",
        "semantic_entry_trigger",
        "semantic_confirmation_filters",
        "semantic_stop_loss_logic",
        "semantic_take_profit_logic",
        "semantic_trailing_logic",
        "semantic_position_management",
        "semantic_timeframe_usage",
        "semantic_volume_usage",
        "semantic_long_short_mode",
        "semantic_key_indicators",
        "semantic_risk_model",
        "semantic_suitable_markets",
        "semantic_weaknesses",
        "semantic_confidence",
        "candidate_profile",
        "suitability_notes",
        "quality_flags",
        "duplicate_cluster",
        "lineage_cluster",
        "keep_priority",
    ]

    for col in ordered_cols:
        if col not in merged.columns:
            merged[col] = pd.NA

    merged = merged[ordered_cols].sort_values(by=["family", "logic_family", "csv_name", "script_id"], na_position="last").reset_index(drop=True)
    merged.to_csv(OUTPUT_CSV, index=False, quoting=csv.QUOTE_MINIMAL)
    print(f"wrote {OUTPUT_CSV}")
    print(f"rows: {len(merged)}")
    print(f"semantic-covered sample rows: {merged['semantic_summary'].notna().sum()}")


if __name__ == "__main__":
    main()
