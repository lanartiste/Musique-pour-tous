# "USE this Fibo for Sniper Entry" reel (Wealth Max Capital, gold)

## What the reel shows
The reel has no narration (music only). Everything is on screen, on gold:
- **Anchor leg:** a swing leg is marked (IND = inducement, BOS, CHoCH). A Fibonacci tool projects it.
- **Levels:** zone pairs at multiples of the leg. Reading the prices on screen, they sit at about ±1/1.5, −2/−2.5, +3/+3.5 and −4/−4.5 of the leg (the ICT "standard deviation" projections).
- **Long:** buy limit at the −4 zone with the stop under −4.5. The target is the upper zone; the position tool shows RR 7.31.
- **Short:** sell limit at the +3 zone with the stop above +3.5. The target is 0.382; the tool shows RR 2.88.
- **Evidence:** two hand-picked examples. No statistics.

## Mechanical version (`trading-desk/fib_sd_sniper.pine`)
- **Leg:** the last confirmed 5-bar swing high H and swing low L (R = H − L, at least 1 ATR).
- **Orders:** buy limit at L − k·R with the stop at L − (k+0.5)·R; sell limit at H + k·R with the stop at H + (k+0.5)·R. The two orders are OCA, and both are refreshed at every new swing.
- **Target:** a fixed 3R, or back to the leg (RR = 2k).
- **Control:** an INVERT input trades the breakout of the zone instead.

## TradingView Deep Backtesting, COMEX:GC1! 5m, 2024-01 → 2026-12, 1 contract, $2.50/side + 1 tick
| Variant | Trades | Win % | PF | Net | Max DD |
|---|---|---|---|---|---|
| k = 2, target 3R | 1292 | 23% | **0.97** | −$9,630 | $41,338 |
| k = 4, target = back to leg (RR 8, as reel) | 294 | 10% | **0.98** | −$1,660 | $22,853 |

In the k = 4 run, longs scored PF 1.38 and shorts 0.48. That is gold's 2024–26 bull trend: buying dips won and fading rallies lost. The projection levels themselves add nothing.

## Verdict
**No edge.**
- The fills at the deep zones are rare, and the 7–8R wins pay for the many losers only about 1:1, which is break-even before real costs.
- The reel shows the two times it worked.
- **Not adopted.** The Pine script stays as a study tool: it draws the projected zones.
