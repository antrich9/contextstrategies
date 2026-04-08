#!/usr/bin/env python3
"""Analyze Pine Script files and build a refined code-aware strategy logic catalog."""

from __future__ import annotations

import re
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
    "uses_donchian": [r"donchian", r"ta\.highest\s*\(", r"ta\.lowest\s*\("] ,
    "uses_bbands": [r"ta\.bb\s*\(", r"bollinger", r"bbands?"],
    "uses_stochastic": [r"ta\.stoch\s*\("],
    "uses_volume": [r"\bvolume\b", r"obv", r"money\s*flow", r"volum"],
    "uses_mtf": [r"request\.security\s*\(", r"security\s*\("],
    "uses_session_filter": [r"input\.session\s*\(", r"\bsession\s*\.", r"\b(?:london|asia|asian|new york|killzone|ny)\b", r"not\s+na\s*\(\s*time\s*\("],
    "uses_fvg": [r"fair\s+value\s+gap", r"\bfvg\b", r"\bcfvg\b", r"\bifvg\b", r"\bbfvg\b"],
    "uses_orderblock": [r"order\s*block", r"\borderblock\b", r"\bob\b"],
    "uses_market_structure": [r"\bchoch\b", r"\bbos\b", r"market\s*structure", r"\bmss\b", r"\bmsb\b", r"swing\s*high", r"swing\s*low", r"pivot\s*high", r"pivot\s*low"],
    "uses_liquidity": [r"liquidity", r"sweep", r"\bpdh\b", r"\bpdl\b", r"pdhl", r"buy\s*side", r"sell\s*side", r"bsl", r"ssl"],
    "uses_breakout": [r"breakout", r"break\s*of", r"channel\s*break", r"range\s*break", r"ta\.highest\s*\([^)]+\)", r"ta\.lowest\s*\([^)]+\)"] ,
    "uses_trailing_stop": [r"trail_offset\s*=", r"trail_points\s*=", r"trailing", r"break\s*even", r"breakeven", r"move\s*to\s*be", r"trail\w*"],
    "uses_fixed_stop": [r"stop\s*=", r"loss\s*=", r"stoploss", r"stop_loss", r"\bsl\b"],
    "uses_fixed_target": [r"limit\s*=", r"profit\s*=", r"take\s*profit", r"takeprofit", r"\btp\b"],
    "uses_r_multiple": [r"\b\d+(?:\.\d+)?\s*R\b", r"risk[:=_ ]", r"reward[:=_ ]", r"rr\b", r"riskReward"],
    "uses_long_entries": [r"strategy\.long", r"longcondition", r"long_condition", r"enterlong", r"longentry", r'"long"', r"'long'"],
    "uses_short_entries": [r"strategy\.short", r"shortcondition", r"short_condition", r"entershort", r"shortentry", r'"short"', r"'short'"],
    "uses_strategy_exit": [r"strategy\.exit\s*\("],
    "uses_strategy_close": [r"strategy\.close\s*\("],
}

INDICATOR_ORDER = [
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

CONTEXT_ORDER = [
    ("mtf", "uses_mtf"),
    ("session_filter", "uses_session_filter"),
    ("fvg", "uses_fvg"),
    ("orderblock", "uses_orderblock"),
    ("market_structure", "uses_market_structure"),
    ("liquidity", "uses_liquidity"),
    ("breakout", "uses_breakout"),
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


def detect_trade_direction(flags: dict[str, bool]) -> str:
    has_long = flags.get("uses_long_entries", False)
    has_short = flags.get("uses_short_entries", False)
    if has_long and has_short:
        return "long_short"
    if has_long:
        return "long_only"
    if has_short:
        return "short_only"
    return "unknown"


def pick_first_matching_label(text: str, rules: list[tuple[str, list[str]]], default: str = "unknown") -> str:
    for label, patterns in rules:
        if has_pattern(text, patterns):
            return label
    return default


def labels_from_flags(flags: dict[str, bool], ordered_flags: list[tuple[str, str]]) -> list[str]:
    return [label for label, flag in ordered_flags if flags.get(flag, False)]


def join_labels(labels: list[str]) -> str:
    return ",".join(labels)


def infer_bias_model(flags: dict[str, bool], indicators: set[str], contexts: set[str]) -> str:
    if "mtf" in contexts:
        return "htf_bias"
    if "market_structure" in contexts:
        return "structure_bias"
    if {"ema", "supertrend", "donchian"} & indicators:
        return "trend_filter"
    if "session_filter" in contexts:
        return "session_bias"
    return "none"


def infer_entry_trigger(flags: dict[str, bool], indicators: set[str], contexts: set[str]) -> str:
    if "fvg" in contexts:
        return "fvg_tap"
    if "breakout" in contexts and "donchian" in indicators:
        return "donchian_break"
    if "breakout" in contexts:
        return "range_break"
    if "market_structure" in contexts and "liquidity" in contexts:
        return "liquidity_structure_reversal"
    if "market_structure" in contexts:
        return "structure_shift"
    if "ema" in indicators or "supertrend" in indicators:
        return "trend_pullback_or_cross"
    return "other"


def infer_confirmation_filters(flags: dict[str, bool], indicators: set[str], contexts: set[str]) -> list[str]:
    filters: list[str] = []
    if "volume" in indicators:
        filters.append("volume_confirm")
    if "session_filter" in contexts:
        filters.append("session_filter")
    if "mtf" in contexts:
        filters.append("htf_confirm")
    if "liquidity" in contexts:
        filters.append("liquidity_sweep")
    if "orderblock" in contexts:
        filters.append("orderblock_confirm")
    if "market_structure" in contexts:
        filters.append("structure_confirm")
    if "rsi" in indicators or "macd" in indicators or "adx_dmi" in indicators:
        filters.append("momentum_confirm")
    return filters


def infer_stop_basis(text: str, flags: dict[str, bool], contexts: set[str]) -> str:
    rules = [
        ("atr_multiple", [r"atr\s*\*", r"ta\.atr\s*\(", r"atr_multiplier", r"atr\s*mult"]),
        ("structure_swing", [r"swing\s*low", r"swing\s*high", r"pivot\s*low", r"pivot\s*high", r"lowest\s*\(", r"highest\s*\("]),
        ("liquidity_level", [r"\bpdh\b", r"\bpdl\b", r"pdhl", r"liquidity", r"sweep"]),
        ("percent_offset", [r"percent", r"\b%\b"]),
        ("fixed_price", [r"stop\s*=", r"loss\s*=", r"stoploss", r"stop_loss"]),
    ]
    return pick_first_matching_label(text, rules)


def infer_stop_execution_type(text: str, flags: dict[str, bool]) -> str:
    if flags.get("uses_strategy_exit") and has_pattern(text, [r"stop\s*="]):
        return "strategy_exit_stop"
    if flags.get("uses_strategy_close"):
        return "conditional_close"
    if flags.get("uses_fixed_stop"):
        return "explicit_stop_order"
    return "unknown"


def infer_stop_position(text: str) -> str:
    rules = [
        ("below_structure", [r"swing\s*low", r"pivot\s*low", r"below\s+low", r"low\s*-", r"low\s*\s*-"] ),
        ("above_structure", [r"swing\s*high", r"pivot\s*high", r"above\s+high", r"high\s*\+"] ),
        ("atr_offset", [r"atr\s*\*", r"ta\.atr\s*\("]),
        ("percent_offset", [r"percent", r"\b%\b"]),
    ]
    return pick_first_matching_label(text, rules)


def infer_tp_basis(text: str, flags: dict[str, bool], contexts: set[str]) -> str:
    rules = [
        ("r_multiple", [r"\b\d+(?:\.\d+)?\s*R\b", r"risk[:=_ ]", r"reward[:=_ ]", r"rr\b", r"riskReward"]),
        ("fixed_limit", [r"limit\s*=", r"profit\s*=", r"take\s*profit", r"takeprofit", r"\btp\b"]),
        ("atr_projection", [r"atr\s*\*", r"ta\.atr\s*\("]),
        ("structure_target", [r"previous\s*high", r"previous\s*low", r"swing\s*high", r"swing\s*low", r"\bpdh\b", r"\bpdl\b"]),
    ]
    return pick_first_matching_label(text, rules)


def infer_tp_execution_type(text: str, flags: dict[str, bool]) -> str:
    if flags.get("uses_strategy_exit") and has_pattern(text, [r"limit\s*="]):
        return "strategy_exit_limit"
    if flags.get("uses_strategy_close"):
        return "conditional_close"
    if flags.get("uses_fixed_target"):
        return "explicit_target_order"
    return "unknown"


def infer_trailing_activation(text: str, flags: dict[str, bool]) -> str:
    if not flags.get("uses_trailing_stop"):
        return "none"
    if has_pattern(text, [r"break\s*even", r"breakeven", r"move\s*to\s*be"]):
        return "after_partial_or_be"
    if has_pattern(text, [r"\b\d+(?:\.\d+)?\s*R\b", r"risk[:=_ ]", r"reward[:=_ ]"]):
        return "after_r_threshold"
    return "immediate_or_unspecified"


def infer_trailing_basis(text: str, flags: dict[str, bool]) -> str:
    if not flags.get("uses_trailing_stop"):
        return "none"
    rules = [
        ("atr", [r"trail_offset\s*=.*atr", r"atr.*trail", r"trailing.*atr"]),
        ("r_multiple", [r"trail.*\bR\b", r"break\s*even", r"breakeven", r"move\s*to\s*be"]),
        ("price_points", [r"trail_offset\s*=", r"trail_points\s*="]),
        ("structure", [r"swing\s*low", r"swing\s*high", r"pivot\s*low", r"pivot\s*high"]),
    ]
    return pick_first_matching_label(text, rules)


def infer_position_management(flags: dict[str, bool], tp_basis: str, trailing_basis: str) -> str:
    parts: list[str] = []
    if tp_basis != "unknown":
        parts.append("tp_defined")
    if trailing_basis != "none":
        parts.append("trailing")
    if flags.get("uses_strategy_close"):
        parts.append("conditional_close")
    if not parts:
        return "basic"
    return ",".join(parts)


def infer_timeframe_dependency(contexts: set[str]) -> str:
    if "mtf" in contexts:
        return "mtf_required"
    return "single_tf"


def infer_session_dependency(contexts: set[str]) -> str:
    if "session_filter" in contexts:
        return "session_bound"
    return "session_agnostic"


def infer_volume_dependency(indicators: set[str]) -> str:
    if "volume" in indicators:
        return "volume_required"
    return "volume_agnostic"


def infer_logic_family(bias_model: str, entry_trigger: str, confirmation_filters: set[str], stop_basis: str, tp_basis: str, trailing_basis: str, indicators: set[str], contexts: set[str]) -> str:
    if entry_trigger == "fvg_tap" and "htf_confirm" in confirmation_filters:
        return "fvg_mtf"
    if entry_trigger == "fvg_tap" and "liquidity_sweep" in confirmation_filters:
        return "fvg_liquidity"
    if entry_trigger in {"donchian_break", "range_break"}:
        return "breakout"
    if entry_trigger == "structure_shift":
        return "market_structure"
    if bias_model == "trend_filter" and stop_basis == "atr_multiple":
        return "trend_atr"
    if "volume_confirm" in confirmation_filters:
        return "volume_hybrid"
    if trailing_basis != "none":
        return "trailing_system"
    if "donchian" in indicators:
        return "donchian_breakout"
    return "other"


def summarize_setup(entry_trigger: str, confirmation_filters: list[str], stop_basis: str, tp_basis: str, trailing_basis: str, indicators: list[str], contexts: list[str]) -> str:
    parts = [entry_trigger]
    if indicators:
        parts.append(f"indicators:{','.join(indicators)}")
    if contexts:
        parts.append(f"context:{','.join(contexts)}")
    if confirmation_filters:
        parts.append(f"filters:{','.join(confirmation_filters)}")
    if stop_basis != "unknown":
        parts.append(f"stop:{stop_basis}")
    if tp_basis != "unknown":
        parts.append(f"tp:{tp_basis}")
    if trailing_basis != "none":
        parts.append(f"trail:{trailing_basis}")
    return " | ".join(parts)


def analyze_script(script_path: Path) -> dict[str, Any]:
    text = read_text(script_path)
    flags = extract_feature_flags(text)
    indicators = labels_from_flags(flags, INDICATOR_ORDER)
    contexts = labels_from_flags(flags, CONTEXT_ORDER)
    indicator_set = set(indicators)
    context_set = set(contexts)
    confirmation_filters = infer_confirmation_filters(flags, indicator_set, context_set)
    stop_basis = infer_stop_basis(text, flags, context_set)
    tp_basis = infer_tp_basis(text, flags, context_set)
    trailing_basis = infer_trailing_basis(text, flags)

    bias_model = infer_bias_model(flags, indicator_set, context_set)
    entry_trigger = infer_entry_trigger(flags, indicator_set, context_set)
    logic_family = infer_logic_family(
        bias_model,
        entry_trigger,
        set(confirmation_filters),
        stop_basis,
        tp_basis,
        trailing_basis,
        indicator_set,
        context_set,
    )

    return {
        "script_id": normalize_script_id(script_path.stem),
        "logic_core_type": detect_core_type(text),
        "trade_direction": detect_trade_direction(flags),
        "logic_family": logic_family,
        "bias_model": bias_model,
        "entry_trigger": entry_trigger,
        "confirmation_filters": join_labels(confirmation_filters),
        "indicator_set": join_labels(indicators),
        "context_tags": join_labels(contexts),
        "stop_basis": stop_basis,
        "stop_execution_type": infer_stop_execution_type(text, flags),
        "stop_position": infer_stop_position(text),
        "take_profit_basis": tp_basis,
        "tp_execution_type": infer_tp_execution_type(text, flags),
        "trailing_activation": infer_trailing_activation(text, flags),
        "trailing_basis": trailing_basis,
        "position_management": infer_position_management(flags, tp_basis, trailing_basis),
        "timeframe_dependency": infer_timeframe_dependency(context_set),
        "session_dependency": infer_session_dependency(context_set),
        "volume_dependency": infer_volume_dependency(indicator_set),
        "uses_mtf": flags["uses_mtf"],
        "uses_session_filter": flags["uses_session_filter"],
        "uses_volume": flags["uses_volume"],
        "risk_features": join_labels([
            label
            for label, enabled in [
                ("fixed_stop", flags["uses_fixed_stop"]),
                ("fixed_target", flags["uses_fixed_target"]),
                ("trailing_stop", flags["uses_trailing_stop"]),
                ("r_multiple", flags["uses_r_multiple"]),
                ("atr", flags["uses_atr"]),
            ]
            if enabled
        ]),
        "setup_summary": summarize_setup(entry_trigger, confirmation_filters, stop_basis, tp_basis, trailing_basis, indicators, contexts),
    }


def load_base_catalog(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Base catalog not found: {path}")
    df = pd.read_csv(path)
    df["script_id"] = df["script_id"].apply(normalize_script_id)
    return df


def build_logic_catalog() -> pd.DataFrame:
    rows = [analyze_script(script_path) for script_path in sorted(PINE_DIR.glob("USER_*.pine"))]
    logic_df = pd.DataFrame(rows)
    base_df = load_base_catalog(CATALOG_PATH)
    merged = logic_df.merge(base_df, on="script_id", how="left")
    merged = merged.sort_values(by=["logic_family", "entry_trigger", "csv_name", "script_id"], na_position="last").reset_index(drop=True)
    return merged


def print_summary(df: pd.DataFrame) -> None:
    print(f"scripts analyzed: {len(df)}")
    print("logic family counts:")
    for label, count in df["logic_family"].fillna("unknown").value_counts().head(12).items():
        print(f"  {label}: {count}")
    print("entry trigger counts:")
    for label, count in df["entry_trigger"].fillna("unknown").value_counts().head(12).items():
        print(f"  {label}: {count}")
    print("stop basis counts:")
    for label, count in df["stop_basis"].fillna("unknown").value_counts().head(12).items():
        print(f"  {label}: {count}")
    print("take profit basis counts:")
    for label, count in df["take_profit_basis"].fillna("unknown").value_counts().head(12).items():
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
        "uses_mtf",
        "uses_session_filter",
        "uses_volume",
    ]
    for column in output_columns:
        if column not in logic_catalog.columns:
            logic_catalog[column] = None
    logic_catalog.to_csv(OUTPUT_PATH, index=False, columns=output_columns)
    print_summary(logic_catalog)
