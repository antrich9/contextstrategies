#!/usr/bin/env python3
"""Run a semantic extraction batch through the OpenAI Responses API.

Requires:
- OPENAI_API_KEY in the environment
Optional:
- OPENAI_MODEL (default: gpt-5-mini)

Reads semantic_batch_sample.jsonl and writes:
- strategy_semantic_catalog_sample.jsonl
- strategy_semantic_catalog_sample.csv
- strategy_semantic_run_state.json
"""

from __future__ import annotations

import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

BATCH_PATH = Path("semantic_batch_sample.jsonl")
OUTPUT_JSONL = Path("strategy_semantic_catalog_sample.jsonl")
OUTPUT_CSV = Path("strategy_semantic_catalog_sample.csv")
STATE_PATH = Path("strategy_semantic_run_state.json")
API_URL = "https://api.openai.com/v1/responses"
MODEL = os.environ.get("OPENAI_MODEL", "gpt-5-mini")
TIMEOUT_SECONDS = 180
RETRY_LIMIT = 4
RETRY_BASE_SECONDS = 3

CSV_FIELDS = [
    "script_id",
    "file_name",
    "csv_name",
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
    "raw_response_id",
]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing batch input: {path}")
    items: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {"completed_script_ids": []}
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def normalize_list(value: Any) -> str:
    if isinstance(value, list):
        return ",".join(str(item) for item in value)
    if value is None:
        return ""
    return str(value)


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def append_csv(path: Path, payload: dict[str, Any]) -> None:
    file_exists = path.exists()
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerow({key: payload.get(key, "") for key in CSV_FIELDS})


def extract_text_output(response_json: dict[str, Any]) -> str:
    if isinstance(response_json.get("output_text"), str) and response_json["output_text"].strip():
        return response_json["output_text"].strip()

    parts: list[str] = []
    for item in response_json.get("output", []):
        for content in item.get("content", []):
            text = content.get("text")
            if text:
                parts.append(text)
    joined = "\n".join(parts).strip()
    if not joined:
        raise ValueError("No text content found in API response")
    return joined


def call_responses_api(prompt: str) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY is not set")

    body = {
        "model": MODEL,
        "input": prompt,
        "text": {
            "format": {
                "type": "json_object"
            }
        },
    }
    data = json.dumps(body).encode("utf-8")

    request = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    last_error: Exception | None = None
    for attempt in range(1, RETRY_LIMIT + 1):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body_text = exc.read().decode("utf-8", errors="replace")
            last_error = RuntimeError(f"HTTP {exc.code}: {body_text}")
            if exc.code in {429, 500, 502, 503, 504} and attempt < RETRY_LIMIT:
                time.sleep(RETRY_BASE_SECONDS * attempt)
                continue
            raise last_error
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt < RETRY_LIMIT:
                time.sleep(RETRY_BASE_SECONDS * attempt)
                continue
            raise
    if last_error:
        raise last_error
    raise RuntimeError("Unknown API failure")


def run() -> None:
    batch_items = load_jsonl(BATCH_PATH)
    state = load_state()
    completed = set(state.get("completed_script_ids", []))

    remaining = [item for item in batch_items if item.get("script_id") not in completed]
    print(f"batch items: {len(batch_items)}")
    print(f"already completed: {len(completed)}")
    print(f"remaining: {len(remaining)}")

    for index, item in enumerate(remaining, start=1):
        script_id = item.get("script_id")
        print(f"[{index}/{len(remaining)}] analyzing {script_id} ...", flush=True)
        response_json = call_responses_api(item["prompt"])
        output_text = extract_text_output(response_json)
        semantic = json.loads(output_text)

        record = {
            "script_id": script_id,
            "file_name": item.get("file_name"),
            "csv_name": item.get("csv_name"),
            "summary": semantic.get("summary", ""),
            "market_regime": semantic.get("market_regime", ""),
            "strategy_archetype": semantic.get("strategy_archetype", ""),
            "bias_logic": semantic.get("bias_logic", ""),
            "entry_trigger": semantic.get("entry_trigger", ""),
            "confirmation_filters": normalize_list(semantic.get("confirmation_filters")),
            "stop_loss_logic": semantic.get("stop_loss_logic", ""),
            "take_profit_logic": semantic.get("take_profit_logic", ""),
            "trailing_logic": semantic.get("trailing_logic", ""),
            "position_management": semantic.get("position_management", ""),
            "timeframe_usage": semantic.get("timeframe_usage", ""),
            "volume_usage": semantic.get("volume_usage", ""),
            "long_short_mode": semantic.get("long_short_mode", ""),
            "key_indicators": normalize_list(semantic.get("key_indicators")),
            "risk_model": normalize_list(semantic.get("risk_model")),
            "suitable_markets": normalize_list(semantic.get("suitable_markets")),
            "weaknesses": normalize_list(semantic.get("weaknesses")),
            "confidence": semantic.get("confidence", ""),
            "raw_response_id": response_json.get("id", ""),
        }

        append_jsonl(OUTPUT_JSONL, {"input": item, "semantic": semantic, "response_id": response_json.get("id")})
        append_csv(OUTPUT_CSV, record)

        completed.add(script_id)
        state["completed_script_ids"] = sorted(completed)
        save_state(state)
        print(f"  saved {script_id}", flush=True)

    print("done")
    print(f"results: {OUTPUT_JSONL}")
    print(f"csv: {OUTPUT_CSV}")


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        raise SystemExit(130)
