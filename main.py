import math
import statistics
from collections import deque
import os
import sys

# Ensure vendor is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vendor import makefun_bars

LOOKBACK_1 = 30
LOOKBACK_2 = 120
LOOKBACK_3 = 360
VOL_LOOKBACK = 120
MAX_HISTORY = 360

# Per-symbol state
close_history = {}
ret1_history = {}
ret5_history = {}
vol_history = {}

def get_closes(symbol):
    if symbol not in close_history:
        close_history[symbol] = deque(maxlen=MAX_HISTORY)
    return close_history[symbol]

def get_ret1(symbol):
    if symbol not in ret1_history:
        ret1_history[symbol] = deque(maxlen=MAX_HISTORY)
    return ret1_history[symbol]

def get_ret5(symbol):
    if symbol not in ret5_history:
        ret5_history[symbol] = deque(maxlen=MAX_HISTORY)
    return ret5_history[symbol]

def get_vols(symbol):
    if symbol not in vol_history:
        vol_history[symbol] = deque(maxlen=MAX_HISTORY)
    return vol_history[symbol]

def stddev(values):
    if len(values) < 2:
        return 0.0
    return statistics.stdev(values)

def median(values):
    if not values:
        return 0.0
    return statistics.median(values)

def on_hello(state):
    seed = state.hello.get("seed", 0)

def on_batch(state, batch):
    if state.warming_up:
        for sym_info in state.hello["symbols"]:
            sym = sym_info["symbol"]
            c = state.close(sym)
            if c is not None:
                closes = get_closes(sym)
                closes.append(float(c))
                if len(closes) >= 2:
                    r1 = math.log(closes[-1] / closes[-2])
                    r1s = get_ret1(sym)
                    r1s.append(r1)
                    if len(r1s) >= VOL_LOOKBACK:
                        v = stddev(list(r1s)[-VOL_LOOKBACK:])
                        get_vols(sym).append(v)
                if len(closes) >= 6:
                    r5 = math.log(closes[-1] / closes[-5])
                    get_ret5(sym).append(r5)
        return []

    orders = []
    traded_symbols_this_bar = set()

    symbols = [s["symbol"] for s in state.hello["symbols"]]

    for sym in symbols:
        c = state.close(sym)
        closes = get_closes(sym)
        if c is not None:
            closes.append(float(c))
        
        if len(closes) < MAX_HISTORY:
            continue

        r1 = math.log(closes[-1] / closes[-2])
        r1s = get_ret1(sym)
        r1s.append(r1)

        r5 = math.log(closes[-1] / closes[-5])
        r5s = get_ret5(sym)
        r5s.append(r5)

        recent_r1 = list(r1s)[-VOL_LOOKBACK:]
        vol_1min = stddev(recent_r1)
        vol_scale = max(1e-5, vol_1min)
        get_vols(sym).append(vol_1min)

        vols = list(get_vols(sym))
        med_vol = median(vols) if vols else vol_scale

        ret_30 = math.log(closes[-1] / closes[-30])
        ret_120 = math.log(closes[-1] / closes[-120])
        ret_360 = math.log(closes[-1] / closes[-360])

        score = (
            0.5 * math.tanh(ret_30 / vol_scale) +
            0.3 * math.tanh(ret_120 / vol_scale) +
            0.2 * math.tanh(ret_360 / vol_scale)
        )

        recent_r5 = list(r5s)[-VOL_LOOKBACK:]
        std_r5 = max(1e-5, stddev(recent_r5))
        is_spike = abs(r5) > 1.5 * std_r5

        holding = state.positions.get(sym)
        has_position = holding is not None and holding.qty > 0

        # Check Stop Loss (-2.5% from entry price)
        if has_position:
            avg_cost = holding.cost / holding.qty
            if float(c) < 0.975 * avg_cost:
                if sym not in traded_symbols_this_bar:
                    orders.append({
                        "side": "sell",
                        "symbol": sym,
                        "qty": holding.qty,
                        "max_slippage_bps": 150
                    })
                    traded_symbols_this_bar.add(sym)
                    continue

        # Check Exit condition: score < 0.1
        if has_position and score < 0.1:
            if sym not in traded_symbols_this_bar:
                orders.append({
                    "side": "sell",
                    "symbol": sym,
                    "qty": holding.qty,
                    "max_slippage_bps": 150
                })
                traded_symbols_this_bar.add(sym)
                continue

        # Check Entry condition: score > 0.6 and not spike and not holding and cash > 0
        if not has_position and score > 0.6 and not is_spike:
            if sym not in traded_symbols_this_bar and state.cash > 0:
                base_target = 0.25 * state.equity
                if vol_1min > 1.5 * med_vol:
                    base_target = 0.125 * state.equity
                
                max_pos_val = 0.40 * state.equity
                target_val = min(base_target, max_pos_val, float(state.cash))

                if target_val >= 1_000_000:
                    notional = int(target_val)
                    
                    imp = state.impact_bps(sym, notional)
                    if imp is not None and imp > 8:
                        notional = notional * 8 // imp

                    if notional >= 1_000_000 and notional <= state.cash:
                        orders.append({
                            "side": "buy",
                            "symbol": sym,
                            "notional_quote_units": notional,
                            "max_slippage_bps": 150
                        })
                        traded_symbols_this_bar.add(sym)

    return orders

makefun_bars.run(on_batch, on_hello=on_hello)
