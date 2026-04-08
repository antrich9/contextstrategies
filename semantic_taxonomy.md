# Semantic Taxonomy Normalization

Use these normalization targets when reviewing or post-processing semantic extraction outputs.

## Market regime
Allowed values:
- trend
- breakout
- reversal
- range
- hybrid
- unknown

## Timeframe usage
Allowed values:
- single_tf
- mtf
- session_driven
- unknown

## Volume usage
Allowed values:
- required
- supporting
- none
- unknown

## Long/short mode
Allowed values:
- both
- long_only
- short_only
- unknown

## Preferred archetype buckets
Normalize freeform semantic archetypes into one of these buckets when possible:

- fvg_htf_retracement
- fvg_fib_retracement
- liquidity_sweep_reversal
- liquidity_sweep_fvg_reversal
- donchian_breakout_trend
- session_range_breakout
- trend_pullback
- trend_continuation_breakout
- indicator_combo_trend
- volume_trend_continuation
- market_structure_breakout
- support_resistance_reversal
- elliott_wave_trend
- volatility_breakout_trend
- other

## Normalization notes
- Merge minor wording variants into one preferred bucket.
- Prefer fewer stable archetypes over many near-duplicates.
- If a script is too ambiguous, keep `other` rather than inventing a thin category.
- Suitable market labels should stay conservative and be reviewed separately from archetype normalization.
