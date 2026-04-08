#!/usr/bin/env python3
"""Prepare full-corpus semantic rollout chunks from the logic catalog."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

LOGIC_CATALOG_PATH = Path("strategy_logic_catalog.csv")
SCHEMA_PATH = Path("strategy_semantic_schema.md")
PINE_DIR = Path("/home/guiuser/.openclaw/workspace/pine_scripts")
OUTPUT_DIR = Path("semantic_full_chunks")
CHUNK_SIZE = 5
MAX_CODE_CHARS = 12000


def read_code(file_name: str) -> str:
    return (PINE_DIR / file_name).read_text(encoding="utf-8", errors="replace")[:MAX_CODE_CHARS]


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
    df = pd.read_csv(LOGIC_CATALOG_PATH)
    schema_text = SCHEMA_PATH.read_text(encoding="utf-8")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for old in OUTPUT_DIR.glob("chunk_*.json"):
        old.unlink()

    prepared: list[dict[str, Any]] = []
    for _, row in df.sort_values(by=["logic_family", "csv_name", "script_id"], na_position="last").iterrows():
        file_name = row.get("file_name")
        if not isinstance(file_name, str) or not file_name:
            continue
        prepared.append({
            "script_id": row.get("script_id"),
            "file_name": file_name,
            "csv_name": row.get("csv_name"),
            "logic_family": row.get("logic_family"),
            "prompt": build_prompt(row, schema_text, read_code(file_name)),
        })

    for idx in range(0, len(prepared), CHUNK_SIZE):
        chunk = prepared[idx:idx + CHUNK_SIZE]
        out_path = OUTPUT_DIR / f"chunk_{(idx // CHUNK_SIZE) + 1:04d}.json"
        out_path.write_text(json.dumps(chunk, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "item_count": len(prepared),
        "chunk_size": CHUNK_SIZE,
        "chunk_count": (len(prepared) + CHUNK_SIZE - 1) // CHUNK_SIZE,
        "schema": str(SCHEMA_PATH),
    }
    (OUTPUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
