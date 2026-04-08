#!/usr/bin/env python3
"""Analyze Pine Script files and build a code-aware strategy logic catalog."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

PINE_DIR = Path("/home/guiuser/.openclaw/workspace/pine_scripts")
CATALOG_PATH = Path("strategy_catalog.csv")
OUTPUT_PATH = Path("strategy_logic_catalog.csv")
HEX_ID_PATTERN = re.compile(r"USER[^A-F0-9]*([A-F0-9]{32})(?![A-F0-9])", re.IGNORECASE)

FEATURE_PATTERNS: dict[str, list[str]] = {
    "uses_ema": [r"ta\.ema\s*\(", r"\bema\s*="],
    "uses_sma": [r"ta\.sma\s*\(", r"\bsma\s*="],
    "uses_wma": [r"ta\.wma\s*\("],
    "uses_vwma": [r"ta\.vwma\s*\(", r"\bvwap\b", r"ta\.vwap\s*\("],
    "uses_rsi": [r"ta\.rsi\s*\("],
    "uses_macd": [r"ta\.macd\s*\("],
    "uses_adx": [r"ta\.adx\s*\(", r"ta\.dmi\s*\("],
    "uses_atr": [r"ta\.atr\s*\(", r"\batr\b"],
    "uses_supertrend": [r"supertrend", r"ta\.supertrend\s*\("],
    "uses_donchian": [r"donchian", r"ta\.highest\s*\(", r"ta\.lowest\s*\("],
    "uses_bbands": [r"ta\.bb\s*\(", r"bollinger", r"bbands?"],
    "uses_stochastic": [r"ta\.stoch\s*\("],
    "uses_volume": [r"\bvolume\b", r"obv", r"volum", r"money\s*flow"],
    "uses_mtf": [r"request\.security\s*\(", r"security\s*\("],
    "uses_session_filter": [r"input\.session\s*\(", r"\bsession\s*\.", r"\b(?:london|asia|asian|new york|killzone|ny)\b", r"not\s+na\s*\(\s*time\s*\("],
    "uses_fvg": [r"fair\s+value\s+gap", r"\bfvg\b", r"\bcfvg\b", r"\bifvg\b", r"\bbfvg\b"],
    "uses_orderblock": [r"order\s*block", r"\bob\b"],
    "uses_market_structure": [r"\bchoch\b", r"\bbos\b", r"market\s*structure", r"swing\s*high", r"swing\s*low", r"pivot\s*high", r"pivot\s*low"],
    "uses_liquidity": [r"liquidity", r"sweep", r"\bpdh\b", r"\bpdl\b", r"pdhl", r"buy\s*side", r"sell\s*side"],
    "uses_breakout": [r"breakout", r"break\s*of", r"ta\.highest\s*\([^\n]+\)", r"ta\.lowest\s*\([^\n]+\)"],
    "uses_trailing_stop": [r"trail_offset\s*=", r"trail_points\s*=", r"trailing", r"trail\w*"],
    "uses_fixed_stop": [r"stop\s*=", r"loss\s*=", r"sl\b", r"stoploss"],
    "uses_fixed_target": [r"limit\s*=", r"profit\s*=", r"tp\b", r"take\s*profit"],
    "uses_r_multiple": [r"\b\d+(?:\.\d+)?\s*R\b", r"risk[:=_ ]", r"reward[:=_ ]"],
}

ENTRY_MODEL_RULES = [
    ("fvg_retracement", ["uses_fvg"]),
    ("breakout", ["uses_breakout"]),
    ("market_structure", ["uses_market_structure"]),
    ("ema_trend", ["uses_ema", "uses_atr"]),
    ("supertrend_trend", ["uses_supertrend"]),
    ("donchian_breakout", ["uses_donchian"]),
]

STOP_TYPE_RULES = [
    ("atr_stop", [r"atr\s*\*", r"ta\.atr\s*\(", r"atr\s*mult", r"atr_multiplier"]),
    ("swing_stop", [r"swing\s*low", r"swing\s*high", r"pivot\s*low", r"pivot\s*high", r"lowest\s*\(", r"highest\s*\("] ),
    ("percent_stop", [r"percent", r"\b%\b"]),
    ("fixed_price_stop", [r"stop\s*=", r"loss\s*="]),
]

STOP_POSITION_RULES = [
    ("below_structure", [r"swing\s*low", r"pivot\s*low", r"low\s*-", r"below\s+low"]),
    ("above_structure", [r"swing\s*high", r"pivot\s*high", r"high\s*\+", r"above\s+high"]),
    ("atr_offset", [r"atr\s*\*", r"ta\.atr\s*\("]),
    ("entry_percent_offset", [r"entry.*%", r"percent", r"\b%\b"]),
]

TAKE_PROFIT_RULES = [
    ("r_multiple_target", [r"\b\d+(?:\.\d+)?\s*R\b", r"risk[:=_ ]", r"reward[:=_ ]"]),
    ("fixed_limit_target", [r"limit\s*=", r"profit\s*="]),
    ("atr_target", [r"atr\s*\*", r"ta\.atr\s*\("]),
    ("structure_target", [r"previous\s*high", r"previous\s*low", r"pdh", r"pdl", r"swing\s*high", r"swing\s*low"]),
]

TRAILING_TYPE_RULES = [
    ("atr_trailing", [r"trail_offset\s*=.*atr", r"atr.*trail", r"trailing.*atr"]),
    ("r_trailing", [r"trail.*\bR\b", r"break\s*even", r"breakeven", r"move\s*to\s*be"]),
    ("price_trailing", [r"trail_offset\s*=", r"trail_points\s*="]),
]


def normalize_script_id(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    match = HEX_ID_PATTERN.search(str(value))
    if not match:
        return None
    return f"USER{match.group(1).lower()}"


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def has_pattern(text: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, text, flags=re.IGNORECASE) for pattern in patterns)


def extract_feature_flags(text: str) -> dict[str, bool]:
    return {name: has_pattern(text, patterns) for name, patterns in FEATURE_PATTERNS.items()}


def detect_core_type(text: str) -> str:
    lowered = text.lower()
    if "strategy(" in lowered:
        return "strategy"
    if "indicator(" in lowered:
        return "indicator"
    return "unknown"


def detect_trade_direction(text: str) -> str:
    lowered = text.lower()
    has_long = any(token in lowered for token in ["strategy.long", "longcondition", "long_condition", '"long"', "'long'"])
    has_short = any(token in lowered for token in ["strategy.short", "shortcondition", "short_condition", '"short"', "'short'"])
    if has_long and has_short:
        return "long_short"
    if has_long:
        return "long_only"
    if has_short:
        return "short_only"
    return "unknown"


def pick_rule_label(text: str, rules: list[tuple[str, list[str]]], default: str = "unknown") -> str:
    for label, patterns in rules:
        if has_pattern(text, patterns):
            return label
    return default


def pick_entry_model(flags: dict[str, bool]) -> str:
    for label, required_flags in ENTRY_MODEL_RULES:
        if all(flags.get(flag, False) for flag in required_flags):
            return label
    return "other"


def build_indicator_set(flags: dict[str, bool]) -> str:
    ordered = [
        ("ema", "uses_ema"),
        ("sma", "uses_sma"),
        ("wma", "uses_wma"),
        ("vwap_vwma", "uses_vwma"),
        ("rsi", "uses_rsi"),
        ("macd", "uses_macd"),
        ("adx_dmi", "uses_adx"),
        ("atr", "uses_atr"),
        ("supertrend", "uses_supertrend"),
        ("donchian", "uses_donchian"),
        ("bollinger", "uses_bbands"),
        ("stochastic", "uses_stochastic"),
        ("volume", "uses_volume"),
    ]
    return ",".join(label for label, flag in ordered if flags.get(flag))


def build_context_tags(flags: dict[str, bool]) -> str:
    ordered = [
        ("mtf", "uses_mtf"),
        ("session_filter", "uses_session_filter"),
        ("fvg", "uses_fvg"),
        ("orderblock", "uses_orderblock"),
        ("market_structure", "uses_market_structure"),
        ("liquidity", "uses_liquidity"),
        ("breakout", "uses_breakout"),
    ]
    return ",".join(label for label, flag in ordered if flags.get(flag))


def summarize_setup(entry_model: str, stop_type: str, take_profit_type: str, trailing_type: str, indicator_set: str, context_tags: str) -> str:
    parts = [entry_model]
    if indicator_set:
        parts.append(f"indicators:{indicator_set}")
    if context_tags:
        parts.append(f"context:{context_tags}")
    if stop_type != "unknown":
        parts.append(f"stop:{stop_type}")
    if take_profit_type != "unknown":
        parts.append(f"tp:{take_profit_type}")
    if trailing_type != "none":
        parts.append(f"trail:{trailing_type}")
    return " | ".join(parts)


def build_logic_family(entry_model: str, indicator_set: str, context_tags: str, stop_type: str, trailing_type: str) -> str:
    indicators = set(filter(None, indicator_set.split(',')))
    context = set(filter(None, context_tags.split(',')))
    if "fvg" in context and "mtf" in context:
        return "fvg_mtf"
    if "fvg" in context and "liquidity" in context:
        return "fvg_liquidity"
    if entry_model == "market_structure":
        return "market_structure"
    if entry_model in {"ema_trend", "supertrend_trend"} and stop_type == "atr_stop":
        return "trend_atr"
    if entry_model == "donchian_breakout":
        return "donchian_breakout"
    if entry_model == "breakout":
        return "breakout"
    if trailing_type != "none":
        return "trailing_system"
    if "volume" in indicators:
        return "volume_hybrid"
    return "other"


def analyze_script(script_path: Path) -> dict[str, Any]:
    text = read_text(script_path)
    flags = extract_feature_flags(text)
    script_id = normalize_script_id(script_path.stem)
    stop_type = pick_rule_label(text, STOP_TYPE_RULES)
    stop_position = pick_rule_label(text, STOP_POSITION_RULES)
    take_profit_type = pick_rule_label(text, TAKE_PROFIT_RULES)
    trailing_type = pick_rule_label(text, TRAILING_TYPE_RULES, default="none") if flags.get("uses_trailing_stop") else "none"
    indicator_set = build_indicator_set(flags)
    context_tags = build_context_tags(flags)
    entry_model = pick_entry_model(flags)
    logic_family = build_logic_family(entry_model, indicator_set, context_tags, stop_type, trailing_type)

    return {
        "script_id": script_id,
        "logic_core_type": detect_core_type(text),
        "trade_direction": detect_trade_direction(text),
        "entry_model": entry_model,
        "logic_family": logic_family,
        "indicator_set": indicator_set,
        "context_tags": context_tags,
        "uses_mtf": flags["uses_mtf"],
        "uses_session_filter": flags["uses_session_filter"],
        "uses_volume": flags["uses_volume"],
        "stop_type": stop_type,
        "stop_position": stop_position,
        "take_profit_type": take_profit_type,
        "trailing_type": trailing_type,
        "risk_features": ",".join(
            label
            for label, enabled in [
                ("fixed_stop", flags["uses_fixed_stop"]),
                ("fixed_target", flags["uses_fixed_target"]),
                ("trailing_stop", flags["uses_trailing_stop"]),
                ("r_multiple", flags["uses_r_multiple"]),
                ("atr", flags["uses_atr"]),
            ]
            if enabled
        ),
        "setup_summary": summarize_setup(entry_model, stop_type, take_profit_type, trailing_type, indicator_set, context_tags),
    }


def load_base_catalog(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Base catalog not found: {path}")
    df = pd.read_csv(path)
    df["script_id"] = df["script_id"].apply(normalize_script_id)
    return df


def build_logic_catalog() -> pd.DataFrame:
    rows = []
    for script_path in sorted(PINE_DIR.glob("USER_*.pine")):
        rows.append(analyze_script(script_path))
    logic_df = pd.DataFrame(rows)
    base_df = load_base_catalog(CATALOG_PATH)
    merged = logic_df.merge(base_df, on="script_id", how="left")
    merged = merged.sort_values(by=["logic_family", "entry_model", "csv_name", "script_id"], na_position="last").reset_index(drop=True)
    return merged


def print_summary(df: pd.DataFrame) -> None:
    print(f"scripts analyzed: {len(df)}")
    print("logic family counts:")
    for label, count in df["logic_family"].fillna("unknown").value_counts().head(12).items():
        print(f"  {label}: {count}")
    print("stop type counts:")
    for label, count in df["stop_type"].fillna("unknown").value_counts().head(10).items():
        print(f"  {label}: {count}")
    print("take profit type counts:")
    for label, count in df["take_profit_type"].fillna("unknown").value_counts().head(10).items():
        print(f"  {label}: {count}")


if __name__ == "__main__":
    if not PINE_DIR.exists():
        raise FileNotFoundError(f"Pine directory not found: {PINE_DIR}")
    logic_catalog = build_logic_catalog()
    output_columns = [
        "script_id",
        "file_name",
        "csv_name",
        "csv_version",
        "meta_name",
        "core_type",
        "family",
        "tags",
        "logic_core_type",
        "logic_family",
        "trade_direction",
        "entry_model",
        "indicator_set",
        "context_tags",
        "stop_type",
        "stop_position",
        "take_profit_type",
        "trailing_type",
        "risk_features",
        "setup_summary",
        "uses_mtf",
        "uses_session_filter",
        "uses_volume",
    ]
    for column in output_columns:
        if column not in logic_catalog.columns:
            logic_catalog[column] = None
    logic_catalog.to_csv(OUTPUT_PATH, index=False, columns=output_columns)
    print_summary(logic_catalog)
