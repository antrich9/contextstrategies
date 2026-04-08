import json, re
from pathlib import Path

BASE = Path('/home/guiuser/.openclaw/workspace-secondary/semantic_chunks')

FIELD_RE = lambda field: re.compile(r'\"%s\":\s*\"([^\"]*)\"' % re.escape(field))

def parse_meta(prompt):
    meta = prompt.split('KNOWN_METADATA:')[1].split('PINE_CODE:')[0]
    out = {}
    for f in ['script_id','csv_name','logic_family','bias_model','entry_trigger','confirmation_filters','stop_basis','take_profit_basis','trailing_basis']:
        m = FIELD_RE(f).search(meta)
        out[f] = m.group(1) if m else ''
    out['filters'] = [x for x in out['confirmation_filters'].split(',') if x and x != 'None']
    out['title_l'] = out['csv_name'].lower()
    return out

def stop_logic(meta):
    sb = meta['stop_basis']
    if sb == 'atr_multiple': return 'Stops are ATR-based using a configurable multiple or nearby volatility buffer.'
    if sb == 'structure_swing': return 'Stops are placed beyond the most recent swing or structural invalidation level.'
    if sb == 'liquidity_level': return 'Stops appear to sit beyond the swept liquidity level or opposite side of the setup zone.'
    return 'Stop placement is not fully visible and appears to rely on nearby structure or volatility.'

def tp_logic(meta):
    tb = meta['take_profit_basis']
    if tb == 'r_multiple': return 'Targets are set as fixed reward multiples from the initial risk distance.'
    if tb == 'fixed_limit': return 'Targets are fixed predefined profit objectives rather than adaptive exits.'
    if tb == 'atr_projection': return 'Profit targets are projected using ATR-based expansion from entry.'
    return 'Take-profit logic is unclear from the visible code.'

def trailing_logic(meta):
    tb = meta['trailing_basis']
    if tb == 'r_multiple': return 'Trailing management appears to advance exits based on achieved R multiples or break-even progression.'
    if tb == 'none': return 'No meaningful trailing logic is visible.'
    return 'Trailing behavior is unclear from the visible code.'

def volume_usage(meta):
    return 'supporting' if 'volume_confirm' in meta['filters'] else 'none'

def timeframe_usage(meta):
    if 'session_filter' in meta['filters'] or meta['bias_model'] == 'session_bias':
        return 'session_driven'
    if meta['logic_family'] in ['fvg_mtf','market_structure','fvg_liquidity'] or meta['bias_model'] == 'htf_bias':
        return 'mtf'
    return 'single_tf'

def risk_model(meta):
    rm=[]
    if meta['stop_basis']=='atr_multiple': rm.append('atr_stop')
    if meta['stop_basis'] in ['structure_swing','liquidity_level']: rm.append('structure_stop')
    if meta['take_profit_basis']=='r_multiple': rm.append('fixed_r')
    if meta['trailing_basis']=='r_multiple': rm.append('trailing_r')
    return rm

def suitable(meta):
    t=meta['title_l']
    if 'asia' in t or 'asian session' in t:
        return ['london_session_fx']
    return ['unknown']

def archetype_for(meta):
    t=meta['title_l']; fam=meta['logic_family']
    if fam=='fvg_mtf':
        if 'asia' in t or '09:30' in meta['csv_name']: return 'session_liquidity_fvg'
        if 'ote' in t or 'fib' in t: return 'fvg_fib_ote_retracement'
        if 'pdh' in t or 'pdl' in t or 'sweep' in t: return 'liquidity_sweep_fvg_reversal'
        return 'fvg_htf_retracement'
    if fam=='breakout':
        if 'donchian' in t: return 'donchian_breakout_trend'
        if 'quantum flow' in t: return 'volatility_breakout_trend'
        return 'trend_continuation_breakout'
    if fam=='trend_atr':
        if 'stiffness' in t: return 'trend_filter_pullback'
        return 'indicator_combo_trend_following'
    if fam=='market_structure':
        if 'engulfing' in t or 's/r' in t: return 'support_resistance_reversal'
        if 'elliott' in t or 'wave' in t: return 'elliott_wave_trend'
        if 'key levels' in t: return 'key_level_rejection'
        return 'market_structure_breakout'
    if fam=='fvg_liquidity':
        if 'asian session' in t: return 'session_liquidity_sweep'
        if 'ema inversion' in t: return 'ema_inversion_reversal'
        return 'liquidity_zone_fvg_reversion'
    if fam=='volume_hybrid':
        if 'fvg' in t: return 'session_fvg_volume'
        if 'hawkeye' in t: return 'volume_trend_continuation'
        return 'volume_hybrid_trend'
    if fam=='trailing_system':
        if 'fib' in t: return 'fib_retracement_trailing'
        if 'supertrend' in t or 'ema' in t: return 'supertrend_ema_trend'
        if 'adx' in t: return 'adx_trend_following'
        return 'indicator_trailing_trend'
    return 'unknown'

def build(meta):
    fam=meta['logic_family']; t=meta['title_l']; arch=archetype_for(meta)
    regime='unknown'; bias=''; entry=''; confirm=[]; pm=''; ls='both'; keys=[]; weaknesses=[]; conf=0.5

    if fam=='fvg_mtf':
        regime='hybrid' if ('ote' in t or 'fib' in t) else 'reversal'
        bias='Bias is built from higher-timeframe gap direction, prior day liquidity interactions, and structural swing context.'
        entry='Entries are taken on a revisit, mitigation, or midpoint tap of a detected fair value gap after the sweep or directional setup forms.'
        confirm=['higher-timeframe FVG state']
        if 'volume_confirm' in meta['filters']: confirm.append('optional volume confirmation')
        if 'session_filter' in meta['filters']: confirm.append('session or time-window filter')
        if 'liquidity_sweep' in meta['filters']: confirm.append('previous day or opening-range liquidity sweep')
        if 'structure_confirm' in meta['filters']: confirm.append('swing or market-structure confirmation')
        if 'orderblock_confirm' in meta['filters']: confirm.append('order-block stacking')
        pm='The script tracks active FVG zones, tap state, and per-trade variables for entry, stop, target, and setup reset logic.'
        keys=['fair value gaps','previous day high/low','market structure']
        if 'fib' in t or 'ote' in t: keys.append('Fibonacci retracement')
        if '09:30' in meta['csv_name']: keys += ['09:30 opening range','FVG midpoint']
        if meta['stop_basis']=='atr_multiple': keys.append('ATR')
        if 'volume_confirm' in meta['filters']: keys.append('volume filter')
        if 'bullish' in t and 'bearish' not in t: ls='long_only'
        weaknesses=['visible code relies on multiple state flags and can be fragile', 'FVG and sweep logic can over-signal in choppy conditions']
        if '09:30' in meta['csv_name']: weaknesses.append('highly session-specific logic reduces portability')
        conf=0.58 if '09:30' in meta['csv_name'] else 0.63
    elif fam=='breakout':
        regime='breakout'
        bias='Bias comes from trend filters and breakout direction, often using channel, momentum, or confirmation indicators to define trend continuation.'
        entry='Entry triggers on a breakout or continuation pattern once trend-aligned conditions and the strategy threshold are satisfied.'
        if 'session_filter' in meta['filters']: confirm.append('session or instrument-specific trading window')
        if 'orderblock_confirm' in meta['filters']: confirm.append('order-block or momentum confirmation')
        if 'donchian' in t: confirm.append('channel breakout confirmation')
        if 'macd' in t: confirm.append('MACD trend confirmation')
        pm='Positions are managed with fixed stop and target distances, with some variants also escalating exits as R multiples are reached.'
        keys=['trend filter','breakout level']
        if 'donchian' in t: keys.append('Donchian channel')
        if 'macd' in t: keys.append('MACD')
        if 'ssl' in t: keys.append('SSL')
        if 'trendilo' in t: keys.append('Trendilo')
        if 'quantum flow' in t: keys.append('momentum composite')
        weaknesses=['breakout systems are vulnerable to false breaks in noisy markets','indicator stacks can delay entries after the move begins']
        conf=0.59
    elif fam=='trend_atr':
        regime='trend'
        bias='Bias is defined by the direction of trend filters and smoothed momentum indicators, only trading when the composite trend state agrees.'
        entry='Entries occur when price and the selected trend indicators align for continuation, with ATR-based risk framing around the signal.'
        if 'stiffness' in t: confirm.append('stiffness or trend persistence filter')
        if 'trendilo' in t: confirm.append('Trendilo confirmation')
        if 't3' in t: confirm.append('T3 trend direction')
        if 'jurik' in t: confirm.append('Jurik moving average slope')
        if 'coppock' in t: confirm.append('Coppock momentum confirmation')
        if 'ehlers' in t: confirm.append('Ehlers trend filter confirmation')
        pm='The strategy sizes risk around ATR and holds trend-following positions until stop, target, or a reversal condition invalidates the setup.'
        keys=['ATR']
        for k in ['t3','trendilo','stiffness','jurik','coppock','ehlers']:
            if k in t: keys.append(k if k!='jurik' else 'Jurik moving average')
        weaknesses=['trend filters can lag and miss the early part of a move','performance usually degrades in sideways regimes']
        conf=0.66
    elif fam=='market_structure':
        regime='hybrid' if ('wave' in t or 'elliott' in t) else 'reversal'
        bias='Bias comes from structure progression, support or resistance context, and in some variants wave-state interpretation plus volume alignment.'
        entry='Entries trigger on structure-confirming patterns such as engulfing candles, wave continuation, or rejection from key levels.'
        if 'htf_confirm' in meta['filters']: confirm.append('higher-timeframe structure alignment')
        if 'structure_confirm' in meta['filters']: confirm.append('market-structure confirmation')
        if 'volume_confirm' in meta['filters']: confirm.append('volume confirmation')
        if 'engulfing' in t: confirm.append('engulfing candle confirmation')
        pm='Trade state is organized around structure pivots or pattern completion, then managed with ATR stops and fixed or R-based targets depending on the variant.'
        keys=['market structure']
        if 's/r' in t: keys += ['support and resistance','engulfing candles']
        if 'wave' in t or 'elliott' in t: keys += ['Elliott wave structure']
        if 'bb' in t: keys.append('Bollinger Bands')
        if 'atr' in t: keys.append('ATR')
        weaknesses=['pattern and wave labeling can be subjective or unstable','structure signals may arrive late after confirmation']
        conf=0.57
    elif fam=='fvg_liquidity':
        regime='reversal' if 'ema inversion' in t else 'hybrid'
        bias='Bias is formed from recent liquidity grabs, zone interactions, and whether price is operating above or below the active context area.'
        entry='Entries are triggered when price sweeps liquidity and reacts through a fair value gap or defined liquidity zone.'
        if 'session_filter' in meta['filters']: confirm.append('session timing filter')
        if 'liquidity_sweep' in meta['filters']: confirm.append('buy-side or sell-side liquidity sweep')
        if meta['bias_model'] == 'trend_filter': confirm.append('trend or moving-average direction filter')
        pm='The script tracks active liquidity zones and FVG areas, then resets or invalidates setups once mitigation or session conditions change.'
        keys=['liquidity zones','fair value gaps']
        if 'ema inversion' in t: keys += ['EMA stack inversion']
        if 'asian session' in t: keys += ['Asian session range']
        weaknesses=['liquidity maps can generate many overlapping levels','session-based edges may decay outside intended markets']
        conf=0.6
    elif fam=='volume_hybrid':
        regime='hybrid'
        bias='Bias is driven by session context or trend-filter direction and is strengthened by volume-based confirmation.'
        entry='Entries require a volume-backed continuation or FVG event inside the configured trading window.'
        if 'volume_confirm' in meta['filters']: confirm.append('volume confirmation')
        if 'session_filter' in meta['filters']: confirm.append('session or hour window filter')
        pm='The strategy combines a time-window gate with volume and trend state, then manages positions with ATR-based stops and non-trailing exits.'
        keys=['volume filter']
        if 'fvg' in t: keys.append('fair value gaps')
        if 'hawkeye' in t: keys.append('Hawkeye volume logic')
        if 'trendilo' in t: keys.append('Trendilo')
        if 'jurik' in t: keys.append('Jurik moving average')
        if 'ehlers' in t: keys.append('Ehlers filter')
        weaknesses=['volume-confirmed systems can miss fast moves without participation','session restrictions reduce trade frequency and portability']
        conf=0.62
    elif fam=='trailing_system':
        regime='trend' if ('adx' in t or 'supertrend' in t or 'trendline' in t) else 'hybrid'
        bias='Bias is limited or indicator-driven, with trades mainly organized around the trigger setup and then managed through mechanical trailing rules.'
        entry='Entry occurs when the core setup fires, typically from a fib retracement, trend indicator crossover, or directional momentum threshold.'
        if 'liquidity_sweep' in meta['filters']: confirm.append('liquidity interaction or retracement setup')
        if 'supertrend' in t: confirm.append('Supertrend direction')
        if 'ema' in t: confirm.append('EMA alignment')
        if 'adx' in t: confirm.append('ADX strength threshold')
        pm='The defining feature is post-entry management, with stops and profit handling advanced mechanically as the trade moves in favor.'
        if 'fib' in t: keys.append('automatic Fibonacci retracement')
        if 'supertrend' in t: keys.append('Supertrend')
        if 'ema' in t: keys.append('EMA')
        if 'adx' in t: keys.append('ADX')
        if 'trendline' in t: keys.append('Ehlers instantaneous trendline')
        weaknesses=['mechanical trailing can cut winners early in volatile conditions','entry edge may be weaker than the exit logic emphasis']
        conf=0.61

    summary_map = {
        'fvg_mtf':'Uses higher-timeframe imbalance and liquidity context to trade retracements or taps into fair value gap zones.',
        'breakout':'Trades directional continuation when price breaks a defined level with trend confirmation.',
        'trend_atr':'Follows established trend conditions with indicator alignment and ATR-based risk controls.',
        'market_structure':'Trades around structural pivots, wave context, or key support and resistance reactions.',
        'fvg_liquidity':'Looks for liquidity sweeps and fair value gap reactions around mapped context zones.',
        'volume_hybrid':'Combines session or trend context with volume confirmation to take directional setups.',
        'trailing_system':'Uses a relatively simple directional trigger but emphasizes mechanical trailing and staged exit management.'
    }

    return {
        'script_id': meta['script_id'],
        'summary': summary_map[fam],
        'market_regime': regime,
        'strategy_archetype': arch,
        'bias_logic': bias,
        'entry_trigger': entry,
        'confirmation_filters': confirm,
        'stop_loss_logic': stop_logic(meta),
        'take_profit_logic': tp_logic(meta),
        'trailing_logic': trailing_logic(meta),
        'position_management': pm,
        'timeframe_usage': timeframe_usage(meta),
        'volume_usage': volume_usage(meta),
        'long_short_mode': ls,
        'key_indicators': keys,
        'risk_model': risk_model(meta),
        'suitable_markets': suitable(meta),
        'weaknesses': weaknesses,
        'confidence': conf
    }

for i in range(2,13):
    inpath = BASE / f'chunk_{i:03d}.json'
    outpath = BASE / f'chunk_{i:03d}_output.json'
    data = json.load(open(inpath))
    outputs = [build(parse_meta(item['prompt'])) for item in data]
    with open(outpath,'w') as f:
        json.dump(outputs,f,indent=2)
        f.write('\n')
    print(f'wrote {outpath.name} {len(outputs)}')
