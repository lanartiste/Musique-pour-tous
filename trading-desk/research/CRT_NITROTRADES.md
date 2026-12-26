# Video 7: Mike Bubayan (NitroTrades), CRT (Candle Range Theory)

Claimed: 70–80% win rate at 1.5R (85% with the re-break). $350–400k in 2.5 years. NQ is the best market, gold is "disgusting".

## Rules (fully mechanical, from the video)
1. **Timeframes:** 15m / 30m / 1H. Play the **first** CRT of the day on whichever of the three forms first.
2. **C1:** mark its high and low. It rolls forward until a setup forms.
3. **C2:** sweeps C1's low (long) or high (short), and its **body closes back inside** C1's range.
4. **Entry:** C3 breaks C2's high (long), with a stop-limit at C2's high.
   - "Re-break" variant: wait for the first break, a pullback, then a second break.
5. **Target:** C1's high (long) or low (short).
6. **Stop:** not a price level. It's placed so that **RR = 1.5**, sometimes 1.3 on tight ranges.
7. **Session:** NY 09:30–12:00 (Asia 20:00–22:00 optional). 1–2 trades a day. Skip Mondays and no-news days, and skip chop.
8. **Bias (1H):** only longs after an extreme 1H low is swept and reclaimed; only shorts after a high is swept and price fails. If price breaks a low and keeps dumping, bias stays bearish.
9. **Management:** no touching. Straight TP or straight SL.

## Test (`crt_nitro.py`, NQ 1m 2021–2026, cost 1 pt)
On the entry bar only the close is used: the path before the fill is unknown, so it's neither a stop nor a target.

Bias codings:
- **bos:** 1H fractal break-of-structure direction.
- **sweep:** 1H sweep-and-reclaim of a confirmed swing.

| Variant | n | Win% | PF | Median risk (pts) | Dev ≤2023 | Hold ≥2024 |
|---|---|---|---|---|---|---|
| Direct break, no bias | 1376 | 41.7 | 0.86 | 12.4 | 0.77 | 0.94 |
| Direct, bias=bos | 1103 | 43.2 | **0.90** | 11.9 | 0.81 | 1.00 |
| Direct, bias=sweep | 1127 | 42.2 | 0.87 | 11.9 | 0.80 | 0.93 |
| Re-break, bias=bos | 917 | 42.5 | 0.89 | 12.6 | 0.82 | 0.97 |
| Re-break, bias=sweep | 946 | 40.5 | 0.81 | 12.1 | 0.71 | 0.92 |
| Re-break sweep, skip Mondays | 760 | 40.7 | 0.82 | | | |
| 15m / 30m / 1H only | 673 / 371 / 293 | 43 / 40 / 41 | 0.89 / 0.80 / 0.81 | | | |
| RR 1.0 | 1376 | 49.1 | 0.81 | | | |
| **Random direction, same entries** | | | **0.83–0.84** | | | |
| No cost: direct bos / random | 1103 | 43.2 | 1.14 / 1.09 | | | |

## Verdict
- **The claimed 70–80% win rate is nowhere near.** Mechanically it's about 42%, while 1.5R needs 40% just to break even before costs.
- The 1H bias adds about +0.05 PF over random. The roughly 12-point stops mean a 1-point cost eats about 8% of R, which turns it into a loser.
- The re-break does **not** raise the win rate, and skipping Mondays doesn't help.
- **The core flaw is structural:** the stop is not tied to any level, so where it sits is just noise.
- **Not tested:** his chop filter, which he says is "mainly experience". News days.
- The one useful thing: fixed TP/SL with no fiddling, and few trades. The desk already does that.
