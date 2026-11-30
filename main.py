"""cbBTC/USDC bar-replay bot: selective momentum with a trailing exit.

A full round trip costs about 26 bps at full size (4 bps fee a side, 2 bps
modelled slippage, constant-product impact), so this bot trades rarely and
only when the tape has already proven it can move:

- Entry: the close is up at least +0.50% over the last 40 bars — real
  momentum, several times the cost of the round trip. It buys with 90% of
  cash. (An offline study of the dev window's bars showed this whole
  parameter neighbourhood — lookbacks 35-45, triggers 0.45-0.55% —
  profitable, while faster triggers and dip-buying all paid the toll to
  whipsaws; the middle of the plateau is what ships.)
- Exit: a trailing stop 0.9% under the highest close since entry, a +4.5%
  take-profit, or after 450 bars. One position at a time, a 15-bar
  cooldown after each exit.
- Fallback: if nothing has triggered by bar 1000, one half-size entry on
  milder momentum (+0.25%) so the bot still takes part; same exits.

Everything is a pure function of the bars seen — no clock, no environment,
no unseeded randomness — so the two graded executions agree byte for byte.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYM = "CBBTC"
MOM_BARS, MOM_MIN = 40, 0.0050
TRAIL, TAKE_PROFIT, MAX_HOLD, COOLDOWN = 0.009, 0.045, 450, 15
LATE_BAR, LATE_MOM, LATE_SHARE = 1000, 0.0025, 50
SPEND_SHARE, SLIP = 90, 150

closes = []
entry_ref = None
peak = None
held_bars = 0
cool = 0
trades = 0


def _buy(state, share):
    spend = state.cash * share // 100
    room = state.weight_room(SYM)
    if room < spend:
        spend = room
    if spend >= 1_000_000:  # at least 1 USDC
        return [{"side": "buy", "symbol": SYM, "notional_quote_units": spend,
                 "max_slippage_bps": SLIP}]
    return []


def on_batch(state, batch):
    global entry_ref, peak, held_bars, cool, trades
    if state.warming_up:
        return []
    price = state.close(SYM)
    if price is None:
        return []
    closes.append(price)
    held = state.positions.get(SYM)
    holding = held is not None and held.qty > 0
    if cool > 0:
        cool -= 1

    if holding:
        if entry_ref is None:
            entry_ref, peak, held_bars = price, price, 0
        peak = max(peak, price)
        held_bars += 1
        if (price / peak - 1.0 <= -TRAIL or price / entry_ref - 1.0 >= TAKE_PROFIT
                or held_bars >= MAX_HOLD):
            entry_ref, peak, held_bars, cool = None, None, 0, COOLDOWN
            trades += 1
            return [{"side": "sell", "symbol": SYM, "qty": held.qty, "max_slippage_bps": SLIP}]
        return []

    if cool > 0 or len(closes) <= MOM_BARS:
        return []
    momentum = closes[-1] / closes[-1 - MOM_BARS] - 1.0
    if momentum >= MOM_MIN:
        return _buy(state, SPEND_SHARE)
    if trades == 0 and state.seq >= LATE_BAR and momentum >= LATE_MOM:
        return _buy(state, LATE_SHARE)
    return []


makefun_bars.run(on_batch)
