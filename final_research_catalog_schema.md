# Final Research Catalog Schema

This schema is the target merged table for Pine strategy research.

## Identity and source
- script_id
- file_name
- csv_name
- csv_version
- meta_name
- meta_description
- meta_script_type

## Baseline classification
- core_type
- family
- tags

## Rule-based logic layer
- logic_family
- bias_model
- entry_trigger
- confirmation_filters
- indicator_set
- context_tags
- stop_basis
- stop_execution_type
- stop_position
- take_profit_basis
- tp_execution_type
- trailing_activation
- trailing_basis
- position_management
- timeframe_dependency
- session_dependency
- volume_dependency
- risk_features
- setup_summary

## Semantic layer
- semantic_summary
- semantic_market_regime
- semantic_archetype
- semantic_archetype_normalized
- semantic_bias_logic
- semantic_entry_trigger
- semantic_confirmation_filters
- semantic_stop_loss_logic
- semantic_take_profit_logic
- semantic_trailing_logic
- semantic_position_management
- semantic_timeframe_usage
- semantic_volume_usage
- semantic_long_short_mode
- semantic_key_indicators
- semantic_risk_model
- semantic_suitable_markets
- semantic_weaknesses
- semantic_confidence

## Future backtest layer
- bt_symbol
- bt_timeframe
- bt_trade_count
- bt_net_profit
- bt_profit_factor
- bt_expectancy
- bt_win_rate
- bt_max_drawdown
- bt_sharpe
- bt_sortino
- bt_run_id

## Research / ranking layer
- candidate_profile
- suitability_notes
- quality_flags
- duplicate_cluster
- lineage_cluster
- keep_priority

## Notes
- Keep semantic fields separate from rule-based fields.
- Prefer merged views over overwriting upstream raw outputs.
- Backtest rows may eventually be one-to-many per script_id; use a separate fact table if needed.
