import json, re
from pathlib import Path

BASE = Path('/home/guiuser/.openclaw/workspace-secondary/semantic_full_chunks')

indicator_patterns = [
    ('atr', r'\batr\b|ta\.atr'), ('ema', r'\bema\b|ta\.ema'), ('sma', r'\bsma\b|ta\.sma'),
    ('wma', r'\bwma\b|ta\.wma'), ('hma', r'hma|hull'), ('vwma', r'vwma'), ('alma', r'alma'),
    ('rsi', r'\brsi\b|ta\.rsi'), ('macd', r'macd'), ('supertrend', r'supertrend'),
    ('adx', r'\badx\b'), ('dmi', r'\bplusdm\b|\bminusdm\b|dirmov'), ('donchian', r'donch|highesthigh|lowestlow'),
    ('vfi', r'\bvfi\b'), ('volume', r'\bvolume\b'), ('obv', r'\bobv\b'), ('vwap', r'vwap'),
    ('bbands', r'boll|bbands'), ('keltner', r'keltner'), ('ttm_squeeze', r'ttm|squeeze'), ('stoch', r'stoch'),
    ('fibonacci', r'fib|fibonacci'), ('pivots', r'pivot'), ('volume_profile', r'poc|profile|volbins|pricebins'),
    ('trendilo', r'trendilo'), ('ehlers_two_pole', r'ehlers|two pole'), ('jma', r'\bjma\b'),
    ('linreg', r'linreg|lsma'), ('roc', r'\broc\b|rate of change'), ('cci', r'\bcci\b'),
]

def extract_metadata(prompt):
    m = re.search(r'KNOWN_METADATA:\s*(\{.*?\})\s*PINE_CODE:', prompt, re.S)
    return json.loads(m.group(1)) if m else {}

def extract_code(prompt):
    m = re.search(r'PINE_CODE:\n(.*)', prompt, re.S)
    return m.group(1) if m else ''

def indicators(code):
    low = code.lower()
    out = []
    for name, pat in indicator_patterns:
        if re.search(pat, low):
            out.append(name)
    return out[:8]

def timeframe_usage(code):
    low = code.lower()
    if 'request.security' in low:
        return 'mtf'
    if 'session' in low or 'time(' in low or 'input.session' in low:
        return 'session_driven'
    return 'single_tf'

def volume_usage(meta, code):
    low = code.lower()
    cf = str(meta.get('confirmation_filters', ''))
    if 'volume_confirm' in cf or any(x in low for x in [' volume', 'vfi', 'obv', 'poc', 'volbins', 'vwma']):
        return 'required' if 'volume_confirm' in cf or any(x in low for x in ['vfi', 'obv', 'poc', 'volbins']) else 'supporting'
    return 'none'

def long_short_mode(code):
    low = code.lower()
    has_long = 'strategy.long' in low or re.search(r'\blong\b', low)
    has_short = 'strategy.short' in low or re.search(r'\bshort\b', low)
    if has_long and has_short:
        return 'both'
    if has_long:
        return 'long_only'
    if has_short:
        return 'short_only'
    return 'unknown'

def market_regime(meta):
    lf = meta.get('logic_family', 'unknown')
    return lf if lf in ['trend', 'range', 'breakout', 'reversal', 'hybrid'] else 'unknown'

def archetype(meta, code):
    et = meta.get('entry_trigger', 'unknown')
    bm = meta.get('bias_model', 'unknown')
    low = code.lower()
    if 'session' in low and ('donch' in low or et == 'donchian_break'):
        return 'session_breakout'
    if 'fib' in low:
        return 'fibonacci_retracement_entry'
    if 'poc' in low or 'profile' in low:
        return 'volume_profile_poc_cross'
    if et == 'donchian_break':
        if bm in ['trend_filter', 'htf_bias']:
            return 'trend_donchian_breakout'
        return 'donchian_breakout'
    if et == 'breakout_retest':
        return 'breakout_retest'
    if et == 'ma_cross':
        return 'moving_average_crossover'
    return f"{bm}_{et}".strip('_') if bm != 'unknown' or et != 'unknown' else 'unknown'

def bias_logic(meta, code, inds):
    bm = meta.get('bias_model', 'unknown')
    if bm == 'trend_filter':
        used = [x for x in inds if x in ['ema', 'sma', 'alma', 'supertrend', 'adx', 'macd', 'trendilo', 'ehlers_two_pole', 'donchian']]
        if used:
            return 'Trend bias comes from directional filters using ' + ', '.join(used[:4]) + '.'
        return 'Trend bias comes from local trend filters.'
    if bm == 'htf_bias':
        return 'Directional bias is gated by higher timeframe or external market context plus local trend filters.'
    if bm == 'structure_bias':
        return 'Bias comes from recent swing structure, breakout levels, or retracement location.'
    if bm == 'oscillator_bias':
        return 'Bias comes from oscillator state and signal-line direction.'
    if bm == 'volatility_bias':
        return 'Bias comes from volatility expansion or contraction state.'
    return 'Bias logic is not clearly separated from the entry conditions.'

def entry_trigger(meta, code):
    et = meta.get('entry_trigger', 'unknown')
    low = code.lower()
    if 'fib' in low:
        return 'Long entries trigger when price retraces to the configured Fibonacci level.'
    if 'crossup' in low and 'poc' in low:
        return 'Entries trigger on price crossing the volume-profile POC, long above and short below.'
    if et == 'donchian_break':
        return 'Entries trigger on breaks of Donchian or recent range extremes once filters align.'
    if et == 'ma_cross':
        return 'Entries trigger on a moving-average crossover after any required filters pass.'
    if et == 'oscillator_cross':
        return 'Entries trigger on oscillator signal crosses after confirmation.'
    return 'Entry trigger is partially ambiguous from the visible code.'

def conf_filters(meta, code):
    c = str(meta.get('confirmation_filters', ''))
    low = code.lower()
    out = []
    mapping = [
        ('volume_confirm', 'volume confirmation'), ('htf_confirm', 'higher timeframe confirmation'),
        ('structure_confirm', 'structure confirmation'), ('liquidity_sweep', 'liquidity sweep condition'),
        ('session', 'session timing filter'), ('trend', 'trend filter'), ('volatility', 'volatility filter')
    ]
    for k, v in mapping:
        if k in c and v not in out:
            out.append(v)
    if 'adx' in low and 'adx' not in c:
        out.append('adx strength filter')
    if 'vfi' in low:
        out.append('vfi trend confirmation')
    if 'macd' in low:
        out.append('macd confirmation')
    return out[:4]

def stop_logic(meta, code):
    sb = meta.get('stop_basis', 'unknown')
    low = code.lower()
    if sb == 'atr_multiple':
        return 'Stop loss is set at an ATR multiple from entry.'
    if sb == 'structure_swing':
        return 'Stop loss is placed beyond a recent swing, channel, or structural reference.'
    if sb == 'fixed_percent':
        return 'Stop loss uses a fixed percentage or fixed distance from entry.'
    if 'strategy.exit' in low and 'stop=' in low:
        return 'Stop loss is defined with a fixed stop order, but the exact basis is only partly clear.'
    return 'No clear stop loss logic is visible.'

def tp_logic(meta, code):
    tb = meta.get('take_profit_basis', 'unknown')
    low = code.lower()
    if tb == 'r_multiple':
        return 'Take profit is set as a fixed reward multiple of initial risk.'
    if tb == 'fixed_limit':
        return 'Take profit uses a fixed limit target based on predefined distance or percentage.'
    if tb == 'fixed_percent':
        return 'Take profit is set at a fixed percentage from entry.'
    if 'strategy.close' in low and 'take profit' in low:
        return 'Position is closed at a simple profit threshold.'
    return 'No clear profit target logic is visible.'

def trailing_logic(meta, code):
    tb = meta.get('trailing_basis', 'unknown')
    low = code.lower()
    if tb in ['none', 'unknown']:
        if 'trail' in low or 'breakeven' in low or 'break-even' in low:
            return 'Trade management appears to move stops with trailing or break-even logic.'
        return 'No meaningful trailing logic is evident.'
    if tb == 'atr_trail':
        return 'Trailing stop follows price using an ATR-based offset.'
    if tb == 'structure_trail':
        return 'Stop trails behind new swing structure.'
    return 'Trailing logic is present but only partly clear.'

def position_management(stop, tp, trailing, code):
    low = code.lower()
    bits = [stop]
    if tp != 'No clear profit target logic is visible.':
        bits.append(tp)
    if trailing != 'No meaningful trailing logic is evident.':
        bits.append(trailing)
    if 'strategy.close(' in low and ('close short' in low or 'close long' in low or 'opposing' in low):
        bits.append('Opposing signals close the current position before reversal.')
    return ' '.join(bits)

def risk_model(meta, stop, tp, trailing):
    out = []
    sb = meta.get('stop_basis', 'unknown')
    tb = meta.get('take_profit_basis', 'unknown')
    tr = meta.get('trailing_basis', 'unknown')
    if sb == 'atr_multiple' or 'ATR multiple' in stop:
        out.append('atr_stop')
    if sb == 'structure_swing':
        out.append('structure_stop')
    if tb in ['r_multiple', 'fixed_limit', 'fixed_percent'] and ('initial risk' in tp or 'fixed' in tp):
        out.append('fixed_r')
    trailing_active = trailing not in ['No meaningful trailing logic is evident.', 'Trailing logic is present but only partly clear.']
    if tr not in ['none', 'unknown'] or trailing_active or 'break-even' in trailing.lower():
        out.append('trailing_r')
    return out or (['structure_stop'] if 'structural' in stop else [])

def suitable(code):
    low = code.lower()
    if 'session' in low and ('forex' in low or 'london' in low):
        return ['london_session_fx']
    if 'cryptocap:total' in low:
        return ['btc_4h_trend']
    return ['unknown']

def weaknesses(meta, vu, regime, trailing):
    w = []
    if regime == 'breakout':
        w.append('Can suffer in choppy false-breakout conditions.')
    if meta.get('stop_basis') == 'atr_multiple':
        w.append('ATR stops can widen after volatility spikes.')
    if vu == 'required':
        w.append('Signal quality may degrade on instruments with unreliable volume data.')
    if 'No meaningful trailing logic' in trailing:
        w.append('Without adaptive trailing, open profits can be given back before exit.')
    return w[:3] or ['Rules are simple and may be sensitive to market regime changes.']

def confidence(meta, code, inds, confs):
    c = 0.6
    if meta.get('entry_trigger') != 'unknown':
        c += 0.07
    if meta.get('stop_basis') != 'unknown':
        c += 0.05
    if meta.get('take_profit_basis') != 'unknown':
        c += 0.05
    if len(inds) >= 3:
        c += 0.05
    if confs:
        c += 0.03
    if len(code) < 1200:
        c -= 0.08
    return max(0.35, min(0.88, round(c, 2)))

for i in range(21, 101):
    items = json.load(open(BASE / f'chunk_{i:04d}.json'))
    results = []
    for item in items:
        prompt = item['prompt']
        meta = extract_metadata(prompt)
        code = extract_code(prompt)
        inds = indicators(code)
        stop = stop_logic(meta, code)
        tp = tp_logic(meta, code)
        trailing = trailing_logic(meta, code)
        confs = conf_filters(meta, code)
        regime = market_regime(meta)
        arch = archetype(meta, code)
        vu = volume_usage(meta, code)
        result = {
            'script_id': item['script_id'],
            'summary': '',
            'market_regime': regime,
            'strategy_archetype': arch,
            'bias_logic': bias_logic(meta, code, inds),
            'entry_trigger': entry_trigger(meta, code),
            'confirmation_filters': confs,
            'stop_loss_logic': stop,
            'take_profit_logic': tp,
            'trailing_logic': trailing,
            'position_management': position_management(stop, tp, trailing, code),
            'timeframe_usage': timeframe_usage(code),
            'volume_usage': vu,
            'long_short_mode': long_short_mode(code),
            'key_indicators': inds,
            'risk_model': risk_model(meta, stop, tp, trailing),
            'suitable_markets': suitable(code),
            'weaknesses': weaknesses(meta, vu, regime, trailing),
            'confidence': confidence(meta, code, inds, confs)
        }
        prefix = {
            'breakout': 'Breakout strategy',
            'trend': 'Trend-following strategy',
            'reversal': 'Reversal strategy',
            'range': 'Range strategy'
        }.get(regime, 'Rule-based strategy')
        summary = f"{prefix} built around {arch.replace('_', ' ')}."
        if confs:
            summary += ' Entries require ' + ', '.join(confs[:2]) + '.'
        result['summary'] = summary
        results.append(result)
    with open(BASE / f'chunk_{i:04d}_output.json', 'w') as f:
        json.dump(results, f, indent=2)
        f.write('\n')
print('done')
