# Which timeframe for Turtle on gold and Bitcoin? → Daily (1D)

Same rules on every timeframe, counted in that timeframe's bars (20-bar high entry, 2×ATR(20) fixed stop, 10-bar low trail).
Nothing tuned but the timeframe. Data: Binance public archive, hourly bars, Gold = PAXGUSDT (from 2020-08), Bitcoin = BTCUSDT.
Judged out of sample: development 2021–2024, holdout 2025–2026. 5m/15m/30m: 2026 only (5-minute data).
Script: `turtle_tf_study.py` · full table (two cost levels): `turtle_tf_study.csv`.

## Profit factor at 0.05% cost per side (normal retail)

| TF | Gold dev | Gold holdout | Bitcoin dev | Bitcoin holdout | Passes both, both assets? |
|---|---|---|---|---|---|
| 5m (2026) | — | 0.37 | — | 0.54 | no |
| 15m (2026) | — | 0.56 | — | 0.60 | no |
| 30m (2026) | — | 0.66 | — | 0.71 | no |
| 1h | 0.20 | 0.74 | 0.93 | 0.74 | no |
| 2h | 0.30 | 0.91 | 1.02 | 0.67 | no |
| 4h | 0.37 | 1.15 | 1.24 | 0.62 | no |
| 8h | 0.47 | 1.24 | 1.75 | 0.86 | no |
| 12h | 0.58 | 2.17 | 1.04 | 1.03 | no (gold dev) |
| **1D** | **1.12** | **2.38** | **1.61** | **1.83** | **yes, the only one** |

## 1D, whole period 2021 → 2026-12 (0.05% cost, 1% risk per trade)

| Asset | Trades | Win | PF | Avg R | Return | Max DD | Profitable years |
|---|---|---|---|---|---|---|---|
| Gold | 48 | 40% | 1.48 | +0.33 | +16% | 5% | 4/6 |
| Bitcoin | 48 | 38% | 1.64 | +0.51 | +26% | 6% | 4/6 |

## Decision
- **The desk trades Turtle on the daily timeframe only.** Edge rises steadily with the timeframe: below 4h it is negative
  even before costs; 1D is the only timeframe positive in development AND holdout on BOTH assets, with the smallest drawdown.
- 8h looked best for Bitcoin in 2021–2024 (PF 1.75) and then failed in 2025–2026 (0.86): the reason to trust out-of-sample, not the best line.
- Cost of this choice: patience. About 8 trades a year per asset, and modest returns at 1% risk.
- Levels: computed once a day after the daily close (Bitcoin 00:00 UTC, gold at the broker's daily close).
  The chart you watch the order on can be any timeframe; the levels stay daily.
