# ICT Scalping (Candice / Chart Fanatics): liquidity sweep + inverted FVG

**Source:** a Chart Fanatics episode with Candice (2h04m; "$1.1M in a single payout").
**Date:** 2026-12-21.
**Data:** Nasdaq-100 1m, 2021-01 → 2026-11, New York time. The same data as the FPT test.

## 1. Rules from the video (with times)

**Market and timeframe**
- NQ futures.
- Entry on the 1m chart. She watches 15s/30s only to judge the speed of the move (0:26:49).

**Kill zones**
- London: **02:00–05:00 ET**. A sweep before 02:00 is ignored (0:05:03).
- Her best London windows: 02:30, 03:00 and 03:40.
- New York: from 09:00 to the 9:30 open and shortly after.

**The sequence**
1. HTF analysis: daily, then the 1h FVG (0:27:58).
2. Premium / discount.
3. A **liquidity pool** (0:22:13): Asia high/low (Asia = 20:00–00:00), the previous day's high/low, the London high/low (for New York), equal highs/lows and LRLR.
4. A **liquidity sweep**: the AMD manipulation (0:04:00).
5. **Displacement and speed** (0:26:14).
6. **Entry on a valid IFVG** (0:23:02–0:25:58):
   - After a low is swept, a bearish FVG forms.
   - A bullish candle **closes its body above it** by more than a tick.
   - Market entry at that close.
   - The aggressive version enters inside the FVG.

**Stop**
- At the swing low or high.
- **Maximum 20–25 pts in London and 30–40 in New York.** "If I need a bigger stop, it is not the entry" (0:32:06–0:33:58).

**Target**
- **Minimum 1:2**, by bracket order (0:36:48).
- Then moved to the nearest liquidity (1h FVG, RTH gap at 25/50/75%).
- Partials, and stop to breakeven once minor liquidity is taken (0:45:00).

**Risk and grading**
- Daily loss limit of $3,000 on a 150k account.
- Trades are graded A+, B+ and C+, with size set by the grade (1:27:00).

## 2. What could not be coded
- The A+/B/C grading and the HTF "confluence" (1h/daily FVG, NWOG/NDOG, SMT with ES).
- Speed on the 15s chart, and "is this a trap?" before the second displacement.
- Discretionary partials and stop moves.

The test covers **the mechanical skeleton**: kill zone, sweep of a pool, IFVG, stop at the swing with a cap, and 1:2.

## 3. Results (1 pt cost per trade)

| | Trades | Win% | PF, no cost | PF with cost | PF 2021–23 | PF 2024–26 |
|---|---|---|---|---|---|---|
| London 2R | 660 | 33.5 | 1.04 | 0.93 | 1.00 | 0.83 |
| London, target = liquidity | 660 | 29.4 | 1.07 | 0.96 | 0.98 | 0.94 |
| **New York 2R** | 492 | 35.2 | 1.05 | **0.99** | 0.91 | 1.09 |
| New York, target = liquidity | 492 | 31.9 | 1.12 | 1.06 | 1.05 | 1.07 |
| Random direction (10 seeds), New York | 492 | | | **0.96** (0.86–1.11) | | |
| Random direction (10 seeds), London | 660 | | | **1.03** (0.94–1.31) | | |

**Robustness**

| Test | London PF | New York PF |
|---|---|---|
| RR 1.5 / 2 / 3, IFVG margin 0.5 / 2 / 5 pts | 0.86–0.99 | 0.96–1.07 |
| Sweep window 10 bars | 0.82 | 0.87 |
| Sweep window 60 bars | 0.94 | 0.98 |
| Body filter (large displacement candle) | 0.93 | 0.99 |

**By year**

| Year | London PF | New York PF |
|---|---|---|
| 2021 | 1.29 | 1.08 |
| 2022 | 1.14 | 0.56 |
| 2023 | 0.64 | 1.27 |
| 2024 | 0.88 | 1.20 |
| 2025 | 0.90 | 1.02 |
| 2026 | 0.68 | 1.01 |

## 4. Verdict
- **London:** negative after costs, and getting worse since 2023. Average stop is 13 pts, so a 1-pt cost eats ~8% of the risk on every trade. She mentions spreads of up to 2.5 pts.
- **New York:** breakeven (PF 0.99–1.06). That is **within the random range** (0.86–1.11). There is no statistical evidence of an edge.
- Not adopted for the desk.
- The "edge" she shows comes from the parts that cannot be coded (grading and confluence), plus a selection of the best trades for the episode, plus copy trading across 20 accounts that multiplies results.

## 5. Files
- `research/ict.py`: the backtest.
- `ict_ifvg_candice.pine`: a TradingView strategy.
  - It draws the pools, the sweeps and the entries, and sends JSON alerts.
  - It has not yet been validated on TradingView (quota).
- `bots/ict_ifvg_bot.py`: a bar-by-bar engine plus a paper broker.
  - The replay matches the backtest. London 2025: 104 trades, PF 0.89, identical. New York 2025: 69 vs 67 trades.
  - It sends no real orders.
