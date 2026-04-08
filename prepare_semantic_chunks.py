#!/usr/bin/env python3
"""Split semantic batch prompts into small chunk files for OpenClaw-native processing."""

from __future__ import annotations

import json
from pathlib import Path

INPUT_PATH = Path("semantic_batch_sample.jsonl")
OUTPUT_DIR = Path("semantic_chunks")
CHUNK_SIZE = 5


def load_items() -> list[dict]:
    items: list[dict] = []
    with INPUT_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def write_chunks(items: list[dict]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUTPUT_DIR.glob("chunk_*.json"):
        old.unlink()

    for idx in range(0, len(items), CHUNK_SIZE):
        chunk = items[idx:idx + CHUNK_SIZE]
        chunk_id = idx // CHUNK_SIZE + 1
        out_path = OUTPUT_DIR / f"chunk_{chunk_id:03d}.json"
        out_path.write_text(json.dumps(chunk, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "input": str(INPUT_PATH),
        "chunk_size": CHUNK_SIZE,
        "chunk_count": (len(items) + CHUNK_SIZE - 1) // CHUNK_SIZE,
        "item_count": len(items),
    }
    (OUTPUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def main() -> None:
    items = load_items()
    write_chunks(items)
    print(f"prepared {len(items)} prompts into {(len(items) + CHUNK_SIZE - 1) // CHUNK_SIZE} chunks")
    print(f"output dir: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
