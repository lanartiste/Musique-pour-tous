# Prior-day POC / value-area pullback ("old-time profitable strategy" reel, Steidlmayer)

## What the reel says
- **Setup:** 30m chart with session breaks on. Draw a fixed-range volume profile over the previous trading day to get the POC, VAL and VAH. "The POC is the strongest."
- **Trade:** "If a clean trend is formed and price pulls back to the previous trading day [levels], this is where you want to execute." Price "snaps, rejects and shows a clean follow-through."
- **Credit:** the narrator credits Peter Steidlmayer (Market Profile).
- **Not given:** stop and target rules. The evidence is hand-picked chart examples.

## Mechanical version (`trading-desk/prior_day_poc_pullback.pine`)
- **Levels:** prior RTH session profile from 5m hlc3/volume, 60 rows, 70% value area.
- **Trend:** up = 30m EMA20 > EMA50 (completed bars) and the RTH open above the prior POC. Down mirrors it.
- **Entry:** 10:00–15:30 NY, the bar touches the level and closes back on the trend side with a candle in the trend direction (the rejection). Enter at the close.
- **Exits:** stop at the bar extreme or 0.5 ATR beyond the level. Target 2R. One trade a day, flat at 15:55.

## TradingView Deep Backtesting, 5m, 2024-01 → 2026-12, 1 contract, $2.50/side + 1 tick
| Market | Levels | Trades | Win % | PF | Net | Max DD |
|---|---|---|---|---|---|---|
| ES1! | POC only | 220 | 35% | **0.83** | −$11,750 | $18,438 |
| NQ1! | POC + VAH/VAL | 339 | 33% | **1.00** | −$430 | $42,163 |

- In both runs longs are about break-even to slightly positive (ES 1.03, NQ 1.16) and shorts lose (ES 0.58, NQ 0.77).
- That is the 2024–26 index bull market, not the levels.

## Verdict
**No edge.**
- The prior-day POC pullback in the trend direction is break-even or worse on both index futures.
- Steidlmayer's Market Profile is a way to read auction context, not a mechanical entry. The reel's examples are the clean ones.
- **Not adopted.** The Pine script stays as a study tool: it plots the prior POC/VAH/VAL and the signals.
