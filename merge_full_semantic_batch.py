#!/usr/bin/env python3
"""Merge produced full-rollout semantic chunk outputs into a batch CSV/JSONL."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

CHUNKS_DIR = Path("semantic_full_chunks")
OUTPUT_JSONL = Path("strategy_semantic_full_batch.jsonl")
OUTPUT_CSV = Path("strategy_semantic_full_batch.csv")

CSV_FIELDS = [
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


def normalize_list(value: Any) -> str:
    if isinstance(value, list):
        return ",".join(str(item) for item in value)
    if value is None:
        return ""
    return str(value)


def load_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(CHUNKS_DIR.glob("chunk_*_output.json")):
        if path.name < "chunk_0001_output.json" or path.name > "chunk_0020_output.json":
            continue
        items = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            raise ValueError(f"Expected list in {path}")
        rows.extend(items)
    return rows


def write_outputs(rows: list[dict[str, Any]]) -> None:
    with OUTPUT_JSONL.open("w", encoding="utf-8") as jsonl_handle:
        for row in rows:
            jsonl_handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as csv_handle:
        writer = csv.DictWriter(csv_handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "script_id": row.get("script_id", ""),
                "summary": row.get("summary", ""),
                "market_regime": row.get("market_regime", ""),
                "strategy_archetype": row.get("strategy_archetype", ""),
                "bias_logic": row.get("bias_logic", ""),
                "entry_trigger": row.get("entry_trigger", ""),
                "confirmation_filters": normalize_list(row.get("confirmation_filters")),
                "stop_loss_logic": row.get("stop_loss_logic", ""),
                "take_profit_logic": row.get("take_profit_logic", ""),
                "trailing_logic": row.get("trailing_logic", ""),
                "position_management": row.get("position_management", ""),
                "timeframe_usage": row.get("timeframe_usage", ""),
                "volume_usage": row.get("volume_usage", ""),
                "long_short_mode": row.get("long_short_mode", ""),
                "key_indicators": normalize_list(row.get("key_indicators")),
                "risk_model": normalize_list(row.get("risk_model")),
                "suitable_markets": normalize_list(row.get("suitable_markets")),
                "weaknesses": normalize_list(row.get("weaknesses")),
                "confidence": row.get("confidence", ""),
            })


def main() -> None:
    rows = load_rows()
    write_outputs(rows)
    print(f"merged {len(rows)} rows")
    print(f"jsonl: {OUTPUT_JSONL}")
    print(f"csv: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
