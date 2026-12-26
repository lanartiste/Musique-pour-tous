# 9 EMA + Fibonacci Pivot Points (@tradexpavan reel, Nifty 5m)

## What the reel shows
The reel is in Hindi; the steps are shown on screen. Indicators: EMA 9 (close) and TradingView "Pivots" (Fibonacci type, timeframe Auto = daily, 15 pivots back).
- **Short:** price under EMA 9 breaks down through a pivot level (S2 in the example). The target is the next level (S3).
- **Long:** after the selloff, price crosses back above EMA 9 at or near a pivot. Small stop under the candle, target the next level up.
  - The example uses the TradingView position tool: 13.75-point stop vs a 51.85-point target, about 1:3.8.
- Only hand-picked examples from Aug 17 '26. No statistics.

## Mechanical version (`trading-desk/ema9_fib_pivots.pine`)
**Pivots:** prior-day Fibonacci pivots: P = (H+L+C)/3; R/S1 = P ± 0.382·range, R/S2 = ± 0.618, R/S3 = ± 1.0.

**Two entry modes:**
- **Mode 1, reversal:** close crosses EMA 9 on a bar that touched a pivot level (± 0.25 ATR).
- **Mode 2, break:** close goes through a pivot level, on the EMA 9 side, with a candle in the trade direction.

**Exits:** stop beyond the signal bar's extreme. Target the next pivot level (at least 1R). Flat at session end. At most 2 trades a day.

## TradingView Deep Backtesting, 5m, 2024-01 → 2026-12, 1 contract
| Market | Mode | Trades | Win % | PF | Net | Max DD |
|---|---|---|---|---|---|---|
| NSE:NIFTY1! | 1 (EMA reversal at pivot) | 1181 | 36% | **0.86** | −211,032 INR | 269,885 INR |
| NSE:NIFTY1! | 2 (pivot break with EMA) | 1283 | 37% | **1.05** | +79,931 INR (≈62 INR per trade) | 121,131 INR |
| CME_MINI:NQ1! | 2 | 1269 | 33% | **1.00** | +$820 | $57,133 |

Cost note: the Nifty runs charged only 2.5 INR per side + 1 tick. Real Nifty futures costs (brokerage, STT, exchange fees, spread) are well over 62 INR per round trip, so mode 2 is **negative after realistic costs**.

## Verdict
**No edge.**
- The reversal version loses. The break version is break-even on Nifty and NQ, and the costs eat it.
- The reel's 1:3.8 trade is real, but it is one hand-picked example. Over about 1,200 trades the win rate falls to 33–37%, and the next-pivot target does not pay enough to cover it.
- **Not adopted.** The Pine script stays as a study tool (EMA 9, P/S/R levels, signal marks, an INVERT input for control tests).
