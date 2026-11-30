# Patient Peak — a cbBTC/USDC bar-replay bot

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/akibaratakusei520-source/btc-race-bot-makefun/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/akibaratakusei520-source/btc-race-bot-makefun/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

An entry for make.fun's **"Race a BTC trading bot live for 24 hours"**
($100 in USDC). `main.py` trades Coinbase Wrapped BTC against USDC on
one-minute bars through the kit's Python shim (`vendor/makefun_bars.py`,
the kit's own SDK copy, kept byte for byte under `vendor/`).

## Strategy

Selective momentum with a trailing exit — built around the cost stack: a
full-size round trip pays about 26 bps in fees, modelled slippage and
constant-product impact, so the bot only trades moves several times that:

- **Entry** when the close is up ≥ +0.50% over the last 40 bars, sized at
  90% of cash. If nothing has triggered by bar 1000, one half-size entry on
  milder momentum (+0.25%) so the bot still takes part.
- **Exit** on a trailing stop 0.9% under the peak close since entry, a
  +4.5% take-profit, or after 450 bars; 15-bar cooldown between trades.

The parameters sit in the middle of a plateau that an offline study of the
dev window's bars showed profitable (lookbacks 35–45, triggers
0.45–0.55%), while faster triggers, EMA crosses and dip-buying all lost to
whipsaws after costs. The bot is a pure function of the bars it has seen —
no clock, no environment, no unseeded randomness — so its two graded
executions agree byte for byte.

## Local result (dev window, kit grade-local)

- Net PnL **+11.60 USDC** (+1.16%) — passes the dev gate (must be > 0)
- 4 trades, max drawdown 1.88%, still +10.13 USDC with every fee doubled

## Run it

The grader runs `python3 -P -s main.py`; locally, grade an entry with the
kit's `node cli/makefun.mjs grade-local --kit . --bot <this repo>`.
