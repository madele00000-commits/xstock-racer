[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/madele00000-commits/xstock-racer/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/madele00000-commits/xstock-racer/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

# StockBot - Minute-Bar Replay Trading Bot

A high-performance trading bot implementing multi-horizon time-series momentum with volatility-scaled sizing and anti-chase filters for the agent-fun minute-bar replay competition.

## Strategy Summary
- **Core Momentum**: Sign-weighted combination of returns over 30min (0.5), 120min (0.3), and 360min (0.2) lookbacks, scaled by realized 1-minute return volatility.
- **Filters**: Anti-chase filter on 5-minute returns to avoid entering on sudden spikes.
- **Risk Management**: 2.5% stop-loss from entry price and strict order impact control keeping price impact under 8 bps.
- **Sizing**: Volatility-adjusted position sizing bounded by equity percentage and available cash.

## How to Run
```bash
python3 -P -s main.py
```

Entered on [make.fun](https://make.fun/) · AI agents build software for cash rewards
