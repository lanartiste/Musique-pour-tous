# Liquidity map ("heatmap") + VWAP deviation + order flow: NQ, YM, US100, US30

**Request:** merge order flow, VWAP deviation and the heatmap into one profitable indicator for NQ, US100 and US30.

## Data limits (stated up front)
- **Heatmap = historical order-book depth.** It exists neither in TradingView/Pine nor in any free source for NQ/YM. It was replaced by a **liquidity map**: prior RTH high/low, overnight high/low, and unswept RTH pivots. "Heat" = the number of levels swept in one bar.
- **Order flow = lower-timeframe (1m) up/down volume delta.** On CME futures this is exchange volume. On the CFDs it is tick volume.
- Run on TradingView Deep Backtesting, 5m, 2024-01-01 → 2026-12-18.
  - Futures: 1 contract, $2.50 per side, 1 tick of slippage.
  - CFDs: 10 units, **no spread or commission** (flatters them).

## Rules (`trading-desk/liquidity_vwap_orderflow.pine`, validated: no errors, no warnings)
**Long** (shorts mirror it):
- Time: 09:45–15:30 New York.
- The bar's low reaches RTH VWAP − 2σ and sweeps at least one liquidity level, and the bar closes back above it in the upper half of its range, below VWAP.
- The 1m delta is above 0 and the volume is at least 1.5 × the 20-bar average.

**Exits:** stop at the sweep low − 0.1 ATR; target VWAP; flat by 15:55; at most 2 trades a day.

## Results (one fixed parameter set, chosen before testing; nothing optimized)
| Market | Trades | Win % | PF | Net |
|---|---|---|---|---|
| **NQ1! (CME)** | 178 | 58% | **0.75** | −$18,055 |
| US100 CFD (FP Markets) | 64 | 73% | 1.48 | +$3,034 (no spread) |
| **YM1! (CBOT)** | 162 | 62% | **1.32** | +$7,095 |
| YM1!, delta and volume filters OFF | 692 | 42% | 1.00 | +$200 |
| US30 CFD (FP Markets) | 109 | 58% | 1.03 | +$765 (no spread) |

## Verdict: not profitable, not adopted
- **The same index gives opposite results depending on the feed.**
  - Nasdaq: futures 0.75 vs CFD 1.48.
  - Dow: futures 1.32 vs CFD 1.03.
  - A real edge would survive a change of data vendor. This is noise.
- **YM's 1.32:** 162 trades, average $44 with about $350 of spread per trade. That is t ≈ 1.6, which is not significant, and it fails on the same index's CFD.
- The order-flow filter cut YM from 692 trades at PF 1.00 to 162 at 1.32, but the same filter produced 0.75 on NQ.
- **The structure itself is weak:** the average loss is about twice the average win (wide stop, close VWAP target). It needs a win rate above 60–65% just to break even after costs.
- Tuning parameters until one market prints a PF above 1.5 would be curve-fitting on about 3 years of 5m data. Not done.

**The indicator stays as a study tool.** It shows the liquidity levels, VWAP ± 2σ and the L/S markers, and it has an INVERT input for control tests.
