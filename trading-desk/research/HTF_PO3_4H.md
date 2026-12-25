# HTF Power of Three: the 4H "wick first" model (YouTube, prop-firm trader, 10 min)

## What the video says
- **Charts:** one indicator ("HTF Power of Three" / open-high-low-close), set to 4H. Execute on 1m.
- **Idea:** a bullish 4H candle usually prints its bottom wick first. Predict the direction, wait for that wick, then trade the rest of the candle.
- **Bias:** from the daily candles. Details are "in my other videos"; this one gives no rules.
- **Accumulation:** sideways price before the new 4H candle opens. Main example: the 10:00 NY 4H candle.
- **Manipulation** (the wick) must sweep a significant low or tap a higher-timeframe FVG.
- **Confirmation:** a new 1m bullish FVG holds, then a CISD (a candle body closes above the open of the move that started the down leg).
- **Exits:** stop at the 4H low. Target the top of the accumulation range "or higher".
- **Evidence:** prop-firm payout dashboards. No backtest.

## Mechanical version (`trading-desk/htf_po3_4h.pine`)
- **Accumulation range:** the high and low of the 60 min before the 4H open.
- **Sweep:** price breaks the accumulation low. Optional: a 1m FVG after the low. Then a CISD close above the open of the bearish run that made the 4H low → long.
- **Exits:** stop at the 4H low − 1 tick. Target the accumulation high (at least 1R), or 2R. Flat at the 4H close.
- **Limits:** one trade per 4H candle, entries within 90 min of its open.
- **Bias:** the prior daily candle's direction.
- Shorts mirror.

## TradingView Deep Backtesting, 1m, 2024-01 → 2026-12, 1 contract, $2.50/side + 1 tick
| Market | Variant | Trades | Win % | PF | Net | Max DD |
|---|---|---|---|---|---|---|
| NQ1! | 10:00 4H only, bias, FVG, target = accumulation high | 381 | 31% | **0.81** | −$56,200 | $82,538 |
| NQ1! | every 4H candle, 2R | 2190 | 34% | **0.88** | −$101,515 | $113,553 |
| ES1! | 10:00 4H only (as video) | 398 | 33% | **0.82** | −$26,728 | $32,608 |

## Verdict
**No edge; it loses on both index futures.**
- The sweep + FVG + CISD sequence fires often, and the 4H low is too far away for a 1m entry to win.
- Whatever works for the author is discretionary selection ("narrative", bias from other videos) plus prop-firm risk management, not this entry model.
- **Not adopted.** The Pine script stays as a study tool: it plots the accumulation range and the signals.
