# EMA 9 x VWAP cross, 3m (Vela platform ad reel)

## What the reel says
- **Claim:** "$255,000 in October with one simple strategy on the 3-minute timeframe" (SPY options).
- **Indicators:** EMA 9 (close) and VWAP (session anchor, source ohlc4).
- **Entries:** EMA 9 crosses below VWAP → puts. EMA 9 crosses above VWAP → calls.
- **Exit:** a candle breaches the EMA 9 → out.
- **The ad:** the rest of the reel shows the Vela AI ("quant") building and "optimizing" the strategy:
  - first backtest: 40% win rate, $2,800 drawdown;
  - then a chop filter, a 1.5 ATR stop and a 3R target;
  - "since July only 35 trades". The presenter himself says that sample is not enough.

## Mechanical version (`trading-desk/ema9_vwap_cross.pine`)
- **Signals:** crossover/crossunder of EMA 9 and session VWAP(ohlc4), RTH only, entries 09:35–15:45 NY. A reverse cross flips the position.
- **Exits:** a close back through the EMA 9 (reel), or the Vela 1.5 ATR stop / 3R target. Flat at 15:55.
- **Daily loss limit:** stop after 2 losing trades in a day.

## TradingView Deep Backtesting, 3m RTH, 2024-01 → 2026-12, 1 contract, $2.50/side + 1 tick
| Market | Exit | Trades | Win % | PF | Net | Max DD |
|---|---|---|---|---|---|---|
| ES1! | close through EMA 9 (reel) | 1394 | 34% | **1.05** | +$13,630 | $23,973 |
| ES1! | 1.5 ATR stop, 3R (Vela "optimized") | 1358 | 27% | **1.04** | +$16,548 | $31,258 |
| NQ1! | close through EMA 9 (reel) | 1383 | 36% | **1.00** | +$1,160 | $34,028 |

- In every run longs lose (PF 0.86–0.93) and shorts win (PF 1.09–1.26). ES's best single trade (+$9,333) was a crash-day short.
- The small profit is a few trend days.
- The drawdown is larger than the 3-year net profit.

## Verdict
**No edge.**
- About $5 per trade on ES, flat on NQ, and the result depends on a handful of selloff days.
- The "$255k in October" is one month with options leverage. The Vela optimization fits 35 trades to recent data (curve fitting).
- **Not adopted.** The Pine script stays as a study tool.
