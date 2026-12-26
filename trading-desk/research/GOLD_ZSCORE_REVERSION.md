# Gold z-score mean reversion 1h (strategy file shown in the Enitrader "LSE Terminal" reel)

## What the reel is
- **The ad:** a Tunisian-Arabic ad for a "quant terminal" (backtest, machine learning, research papers, AI assistant): "the strongest site to test strategies like a pro, free", promoting Enitrader trainings.
- **The strategy:** no strategy is explained. The screen does show the source of `gold_zscore_reversion.py`, so we ported that:
  - "Z-score mean reversion on hourly gold, LONG ONLY."
  - "Fade 2-sigma dips back to the mean, but only when the trend is up (close above the 20-day SMA), a falling-knife guard."
  - "Exit on mean reversion (z >= 0), a 3×ATR stop, or a 5-day time stop."
  - "Volatility-targeted sizing, 15% annualized."
- **The terminal's own results:** its sidebar shows one run at +4.6k and a second gold_zscore_reversion run at **−23,872**.

## Port (`trading-desk/gold_zscore_reversion.pine`)
- **Signal:** z = (close − SMA(2 days)) / stdev(2 days), with 23 bars per day on GC 1h. Enter long at z ≤ −2 when the close is above the 20-day SMA.
- **Exits:** z ≥ 0, a 3×ATR(14) stop from the entry bar, or 5 days.
- **Size:** 1 contract instead of volatility targeting.

## TradingView Deep Backtesting, COMEX:GC1! 1h, 2015-01 → 2026-12, $2.50/side + 1 tick
| Trades | Win % | Avg win | Avg loss | PF | Net | Max DD |
|---|---|---|---|---|---|---|
| 376 | 59% | $1,306 | $2,433 | **0.77** | **−$88,450** | $112,678 |

Over the same period buy-and-hold of one contract made **+$236,140**.

## Verdict
**Loses.** This is the classic mean-reversion profile:
- frequent small wins (59%);
- rare large losses, the worst −$33,235, when the 2-sigma dip turns into a real move and the 3×ATR stop or the gap hits.
- The trend filter does not prevent it.

Even the terminal's own screen showed one run deep in the red. **Not adopted.** The Pine script stays as a study tool.
