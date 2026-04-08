#!/usr/bin/env python3
"""Prepare a semantic-analysis batch from Pine scripts and existing catalogs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

PINE_DIR = Path("/home/guiuser/.openclaw/workspace/pine_scripts")
LOGIC_CATALOG_PATH = Path("strategy_logic_catalog.csv")
SCHEMA_PATH = Path("strategy_semantic_schema.md")
OUTPUT_JSONL = Path("semantic_batch_sample.jsonl")
OUTPUT_CSV = Path("semantic_batch_sample_index.csv")
SAMPLE_SIZE = 60
MAX_CODE_CHARS = 12000
FAMILY_QUOTAS = {
    "fvg_mtf": 15,
    "breakout": 10,
    "trend_atr": 10,
    "market_structure": 8,
    "fvg_liquidity": 7,
    "volume_hybrid": 5,
    "trailing_system": 5,
}


def load_logic_catalog() -> pd.DataFrame:
    if not LOGIC_CATALOG_PATH.exists():
        raise FileNotFoundError(f"Missing logic catalog: {LOGIC_CATALOG_PATH}")
    return pd.read_csv(LOGIC_CATALOG_PATH)


def read_code(file_name: str) -> str:
    path = PINE_DIR / file_name
    return path.read_text(encoding="utf-8", errors="replace")[:MAX_CODE_CHARS]


def choose_sample(df: pd.DataFrame) -> pd.DataFrame:
    chosen_parts: list[pd.DataFrame] = []
    used_script_ids: set[str] = set()

    for family, quota in FAMILY_QUOTAS.items():
        subset = df[df["logic_family"] == family].copy()
        subset = subset[~subset["script_id"].isin(used_script_ids)]
        subset = subset.sort_values(by=["csv_name", "script_id"], na_position="last").head(quota)
        if not subset.empty:
            chosen_parts.append(subset)
            used_script_ids.update(subset["script_id"].dropna().astype(str).tolist())

    chosen = pd.concat(chosen_parts, ignore_index=True) if chosen_parts else df.head(0).copy()
    if len(chosen) < SAMPLE_SIZE:
        remainder = df[~df["script_id"].isin(used_script_ids)].copy()
        remainder = remainder.sort_values(by=["logic_family", "csv_name", "script_id"], na_position="last")
        chosen = pd.concat([chosen, remainder.head(SAMPLE_SIZE - len(chosen))], ignore_index=True)

    return chosen.head(SAMPLE_SIZE).reset_index(drop=True)


def build_prompt(row: pd.Series, schema_text: str, code_text: str) -> str:
    metadata = {
        "script_id": row.get("script_id"),
        "csv_name": row.get("csv_name"),
        "logic_family": row.get("logic_family"),
        "bias_model": row.get("bias_model"),
        "entry_trigger": row.get("entry_trigger"),
        "confirmation_filters": row.get("confirmation_filters"),
        "stop_basis": row.get("stop_basis"),
        "take_profit_basis": row.get("take_profit_basis"),
        "trailing_basis": row.get("trailing_basis"),
    }
    return (
        "You are analyzing a Pine Script trading strategy.\n\n"
        "Return exactly one JSON object following the schema below.\n"
        "Do not add markdown fences or extra commentary.\n"
        "Prefer what the code does over comments or title text.\n\n"
        f"SCHEMA:\n{schema_text}\n\n"
        f"KNOWN_METADATA:\n{json.dumps(metadata, ensure_ascii=False, indent=2)}\n\n"
        f"PINE_CODE:\n{code_text}\n"
    )


def main() -> None:
    df = load_logic_catalog()
    schema_text = SCHEMA_PATH.read_text(encoding="utf-8")
    sample = choose_sample(df)

    with OUTPUT_JSONL.open("w", encoding="utf-8") as jsonl_handle:
        for _, row in sample.iterrows():
            file_name = row.get("file_name")
            if not isinstance(file_name, str) or not file_name:
                continue
            code_text = read_code(file_name)
            payload: dict[str, Any] = {
                "script_id": row.get("script_id"),
                "file_name": file_name,
                "csv_name": row.get("csv_name"),
                "logic_family": row.get("logic_family"),
                "prompt": build_prompt(row, schema_text, code_text),
            }
            jsonl_handle.write(json.dumps(payload, ensure_ascii=False) + "\n")

    sample.to_csv(OUTPUT_CSV, index=False)
    print(f"wrote {OUTPUT_JSONL} and {OUTPUT_CSV}")
    print(f"sample size: {len(sample)}")
    print("logic family mix:")
    for family, count in sample["logic_family"].fillna("unknown").value_counts().items():
        print(f"  {family}: {count}")


if __name__ == "__main__":
    main()
