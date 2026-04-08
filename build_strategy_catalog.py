#!/usr/bin/env python3
"""Build a master strategy catalog from CSV, Pine files, and metadata."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

CSV_CANDIDATES = [
    Path("strategies_list.csv"),
    Path("strategylist.csv"),
    Path("/home/guiuser/strategylist.csv"),
    Path("/home/guiuser/strategies_list.csv"),
]
PINE_DIR = Path("/home/guiuser/.openclaw/workspace/pine_scripts")
OUTPUT_PATH = Path("strategy_catalog.csv")
PINE_PREVIEW_CHARS = 2000
HEX_ID_PATTERN = re.compile(r"USER[^A-F0-9]*([A-F0-9]{32})(?![A-F0-9])", re.IGNORECASE)
FIXED_R_PATTERN = re.compile(r"\b\d+(?:\.\d+)?R\b", re.IGNORECASE)

NAME_TAG_RULES = [
    ("ema", [r"\bema\b"]),
    ("fvg", [r"\bfvg\b", r"\bcfvg\b", r"\bbfvg\b", r"\bifvg\b"]),
    ("breakout", [r"\bbreakout\b"]),
    ("donchian", [r"\bdonchian\b", r"\bdonchain\b"]),
    ("supertrend", [r"\bsuper\s*trend\b"]),
    ("pdhl", [r"\bpdhl\b", r"\bpdh\b", r"\bpdl\b"]),
    ("market_structure", [r"\bchoch\b", r"\bbos\b", r"market\s*structures?", r"\bsmc\b", r"\bmssmsb\b"]),
    ("nnfx", [r"\bnnfx\b"]),
    ("liquidity", [r"\bliquidity\b"]),
    ("orderflow", [r"\borderflow\b", r"\borderblocks?\b", r"\borderblocks?\b"]),
    ("asia_session", [r"\basia\b", r"\basian\b"]),
    ("session_time", [r"\blondon\b", r"\bny\b", r"\bkillzone\b"]),
    ("atr", [r"\batr\b"]),
    ("trail", [r"\btrailing\b", r"\btrail\b"]),
    ("mtf", [r"\bmtf\b", r"\b4h15m\b", r"\bhtf\b", r"multi[-\s]?timeframe"]),
]

CODE_TAG_RULES = [
    ("ema", [r"ta\.(?:ema|sma)\s*\("]),
    ("atr", [r"ta\.atr\s*\("]),
    ("mtf", [r"request\.security\s*\("]),
    ("session_time", [r"\bsession\s*\." , r"input\.session\s*\(", r"time\s*\([^\n)]*session"]),
    ("fvg", [r"\bfvg\b", r"fair\s+value\s+gap"]),
]

FAMILY_PRIORITY = ["fvg", "ema", "breakout", "market_structure", "supertrend", "donchian", "nnfx"]
META_FIELD_CANDIDATES = {
    "meta_name": ["name", "title", "scriptName"],
    "meta_description": ["description", "desc", "summary"],
    "meta_timestamp": ["timestamp", "createdAt", "updatedAt", "time"],
    "meta_script_type": ["scriptType", "type", "kind"],
}


def normalize_script_id(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    if not text:
        return None
    match = HEX_ID_PATTERN.search(text)
    if not match:
        return None
    return f"USER{match.group(1).lower()}"


def get_first_present(payload: dict[str, Any], keys: list[str]) -> Any:
    for key in keys:
        if key in payload:
            return payload.get(key)
    return None


def read_pine_preview(path: Path, limit: int = PINE_PREVIEW_CHARS) -> str | None:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            return handle.read(limit)
    except OSError:
        return None


def infer_core_type(preview: str | None) -> str:
    text = "" if preview is None or pd.isna(preview) else str(preview).lower()
    if "strategy(" in text:
        return "strategy"
    if "indicator(" in text:
        return "indicator"
    return "unknown"


def collect_tags_from_text(text: str | None, rules: list[tuple[str, list[str]]]) -> list[str]:
    haystack = "" if text is None or pd.isna(text) else str(text)
    tags: list[str] = []
    for tag, patterns in rules:
        if any(re.search(pattern, haystack, flags=re.IGNORECASE) for pattern in patterns):
            tags.append(tag)
    if haystack and FIXED_R_PATTERN.search(haystack):
        tags.append("fixed_tp")
    return tags


def determine_family(tags: list[str]) -> str:
    tag_set = set(tags)
    for family in FAMILY_PRIORITY:
        if family in tag_set:
            return family
    return "other"


def dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def resolve_csv_path() -> Path:
    for candidate in CSV_CANDIDATES:
        if candidate.exists():
            return candidate
    searched = ", ".join(str(path) for path in CSV_CANDIDATES)
    raise FileNotFoundError(f"CSV not found. Searched: {searched}")


def load_csv_records(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path, sep="\t", dtype=str, keep_default_na=False, on_bad_lines="skip")
    df.columns = [str(column).strip() for column in df.columns]
    expected = {"name", "id", "version"}
    if not expected.issubset(df.columns):
        raise ValueError(f"CSV missing expected columns {expected}. Found: {list(df.columns)}")
    df["script_id"] = df["id"].apply(normalize_script_id)
    df = df.rename(columns={"name": "csv_name", "version": "csv_version"})
    df = df[["script_id", "csv_name", "csv_version"]]
    df["csv_name"] = df["csv_name"].replace("", pd.NA)
    df["csv_version"] = df["csv_version"].replace("", pd.NA)
    df = df.dropna(subset=["script_id"])
    df = df.drop_duplicates(subset=["script_id"], keep="first")
    return df


def scan_pine_directory(pine_dir: Path) -> pd.DataFrame:
    records: dict[str, dict[str, Any]] = {}

    for pine_path in sorted(pine_dir.glob("USER_*.pine")):
        script_id = normalize_script_id(pine_path.stem)
        if not script_id:
            continue
        records.setdefault(script_id, {})
        records[script_id].update(
            {
                "script_id": script_id,
                "file_name": pine_path.name,
                "pine_preview": read_pine_preview(pine_path),
            }
        )

    for meta_path in sorted(pine_dir.glob("USER_*.pine.meta.json")):
        script_id = normalize_script_id(meta_path.name)
        if not script_id:
            continue
        payload: dict[str, Any] = {}
        try:
            payload = json.loads(meta_path.read_text(encoding="utf-8", errors="replace"))
            if not isinstance(payload, dict):
                payload = {}
        except (OSError, json.JSONDecodeError):
            payload = {}

        record = records.setdefault(script_id, {"script_id": script_id})
        record["meta_file_name"] = meta_path.name
        for output_key, candidates in META_FIELD_CANDIDATES.items():
            record[output_key] = get_first_present(payload, candidates)

    return pd.DataFrame(records.values())


def build_catalog(csv_df: pd.DataFrame, pine_df: pd.DataFrame) -> pd.DataFrame:
    catalog = pine_df.merge(csv_df, on="script_id", how="outer")
    name_source = catalog["csv_name"].fillna(catalog.get("meta_name"))

    name_tags_series = name_source.apply(lambda value: dedupe_preserve_order(collect_tags_from_text(value, NAME_TAG_RULES)))
    code_tags_series = catalog["pine_preview"].apply(lambda value: dedupe_preserve_order(collect_tags_from_text(value, CODE_TAG_RULES)))

    catalog["core_type"] = catalog["pine_preview"].apply(infer_core_type)
    catalog["name_tags"] = name_tags_series.apply(lambda tags: ",".join(tags))
    catalog["code_tags"] = code_tags_series.apply(lambda tags: ",".join(tags))
    catalog["tags"] = [
        ",".join(dedupe_preserve_order(name_tags + code_tags))
        for name_tags, code_tags in zip(name_tags_series, code_tags_series)
    ]
    catalog["family"] = catalog["tags"].apply(lambda value: determine_family([tag for tag in value.split(",") if tag]))

    required_columns = [
        "script_id",
        "file_name",
        "core_type",
        "family",
        "tags",
        "csv_name",
        "csv_version",
        "meta_name",
        "meta_description",
        "meta_script_type",
        "pine_preview",
        "name_tags",
        "code_tags",
        "meta_timestamp",
        "meta_file_name",
    ]
    for column in required_columns:
        if column not in catalog.columns:
            catalog[column] = None

    catalog = catalog.sort_values(by=["family", "csv_name", "script_id"], na_position="last").reset_index(drop=True)
    return catalog


def print_summary(catalog: pd.DataFrame) -> None:
    scripts_found = int(catalog["file_name"].notna().sum())
    matched = int((catalog["file_name"].notna() & catalog["csv_name"].notna()).sum())
    core_counts = catalog["core_type"].fillna("unknown").value_counts().to_dict()

    print(f"scripts found: {scripts_found}")
    print(f"matched csv+pines: {matched}")
    print("count per core_type:")
    for core_type, count in sorted(core_counts.items()):
        print(f"  {core_type}: {count}")


if __name__ == "__main__":
    csv_path = resolve_csv_path()
    if not PINE_DIR.exists():
        raise FileNotFoundError(f"Pine directory not found: {PINE_DIR}")

    csv_records = load_csv_records(csv_path)
    pine_records = scan_pine_directory(PINE_DIR)
    catalog = build_catalog(csv_records, pine_records)

    output_columns = [
        "script_id",
        "file_name",
        "core_type",
        "family",
        "tags",
        "csv_name",
        "csv_version",
        "meta_name",
        "meta_description",
        "meta_script_type",
    ]
    catalog.to_csv(OUTPUT_PATH, index=False, columns=output_columns)
    print_summary(catalog)
