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
