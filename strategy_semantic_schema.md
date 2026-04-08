# Strategy Semantic Extraction Schema

Use this schema when semantically analyzing Pine Script strategies.

## Goals

Extract higher-level strategy mechanics that rule-based parsing misses, while keeping outputs structured and comparable.

## Output format

One JSON object per script.

```json
{
  "script_id": "USER...",
  "summary": "Short plain-English description of what the strategy is trying to do.",
  "market_regime": "trend|range|breakout|reversal|hybrid|unknown",
  "strategy_archetype": "Short normalized label for the main playbook.",
  "bias_logic": "How directional bias is formed.",
  "entry_trigger": "What actually triggers entry.",
  "confirmation_filters": ["..."],
  "stop_loss_logic": "How stop loss is placed/calculated.",
  "take_profit_logic": "How profit target is placed/calculated.",
  "trailing_logic": "How trailing or BE management works.",
  "position_management": "How the position is managed after entry.",
  "timeframe_usage": "single_tf|mtf|session_driven|unknown",
  "volume_usage": "required|supporting|none|unknown",
  "long_short_mode": "long_only|short_only|both|unknown",
  "key_indicators": ["..."],
  "risk_model": ["atr_stop", "fixed_r", "trailing_r", "structure_stop"],
  "suitable_markets": ["btc_4h_trend", "london_session_fx", "unknown"],
  "weaknesses": ["..."],
  "confidence": 0.0
}
```

## Extraction guidance

- Prefer what the code actually does over what variable names suggest.
- Treat names/comments as hints, not ground truth.
- If code is ambiguous, say so in the relevant field and lower confidence.
- Keep strings concise and normalized.
- `strategy_archetype` should be reusable across many scripts, for example:
  - `fvg_htf_retracement`
  - `donchian_breakout_trend`
  - `ema_atr_trend_pullback`
  - `liquidity_sweep_reversal`
  - `session_breakout`
- `suitable_markets` should be conservative and only inferred when the mechanics make it plausible.
- Confidence should reflect code clarity, not optimism.

## Batch workflow

1. Analyze a small batch first.
2. Review outputs against actual Pine code.
3. Refine schema and prompt.
4. Scale up only after consistency is acceptable.
