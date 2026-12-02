import math
from collections import deque
import os
import sys

# Ensure vendor is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vendor import makefun_bars

MAX_HISTORY = 400

# Per-symbol state
close_history = {}

def get_closes(symbol):
    if symbol not in close_history:
        close_history[symbol] = deque(maxlen=MAX_HISTORY)
    return close_history[symbol]

def on_hello(state):
    pass

def on_batch(state, batch):
    # Always record closes for all symbols in hello["symbols"]
    for sym_info in state.hello["symbols"]:
        sym = sym_info["symbol"]
        c = state.close(sym)
        if c is not None:
            closes = get_closes(sym)
            closes.append(int(c))

    if state.warming_up:
        return []

    orders = []
    traded_symbols_this_bar = set()
    quote_scale = state.hello["capital"]["quote_scale"]
    min_notional = 10 ** quote_scale

    symbols = [s["symbol"] for s in state.hello["symbols"]]

    for sym in symbols:
        closes = get_closes(sym)
        if len(closes) < 361:
            continue

        close = closes[-1]
        close_360 = closes[-361]
        close_120 = closes[-121]

        mom360 = close / close_360 - 1.0
        mom120 = close / close_120 - 1.0

        holding = state.positions.get(sym)
        has_position = holding is not None and holding.qty > 0

        # Check EXIT rule: whole position when mom360 < -0.002 (-0.2%)
        if has_position:
            if mom360 < -0.002:
                if sym not in traded_symbols_this_bar:
                    orders.append({
                        "side": "sell",
                        "symbol": sym,
                        "qty": holding.qty,
                        "max_slippage_bps": 150
                    })
                    traded_symbols_this_bar.add(sym)
            # IMPORTANT: do not close and reopen the same position repeatedly — if already long, do nothing unless EXIT triggers.
            continue

        # Check ENTER rule: mom360 > +0.008 (0.8%), mom120 > 0, and no open position
        if not has_position and mom360 > 0.008 and mom120 > 0:
            if sym not in traded_symbols_this_bar and state.cash > 0:
                base_target = state.equity * 22 // 100
                max_pos_val = state.equity * 50 // 100
                target = min(base_target, state.cash, max_pos_val)

                if target < min_notional:
                    continue

                # Reduce notional so estimated impact stays under 8 bps
                imp = state.impact_bps(sym, target)
                while imp is not None and imp > 8 and target >= min_notional:
                    target = target * 8 // imp
                    if target < min_notional:
                        break
                    imp = state.impact_bps(sym, target)

                if target >= min_notional and target <= state.cash:
                    orders.append({
                        "side": "buy",
                        "symbol": sym,
                        "notional_quote_units": target,
                        "max_slippage_bps": 150
                    })
                    traded_symbols_this_bar.add(sym)

    return orders

makefun_bars.run(on_batch, on_hello=on_hello)
