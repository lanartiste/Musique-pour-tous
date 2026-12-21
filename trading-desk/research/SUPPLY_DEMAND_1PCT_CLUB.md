# Video 5: "The 1% Club" (Market Mechanics), supply/demand top-down

## What the video actually is
- About 59 minutes: a trading performance coach and a psychology coach (Sanjeev Sagar), filmed in Santorini.
- Sponsored by their own app, Edgeflow, which blocks trades outside your rules.
- About 80% of it is psychology: fear, comfort zone, MFE/MAE tracking, sizing to what you can tolerate, Kahneman's System 1/2.
- The only live trade (a US30 buy at 10 lots) was **explicitly random**: "enter a random trade… flip a coin". It was opened outside their trading window, with SL/TP at an arbitrary 1:2, and it closed in profit because CPI came out mid-trade.

## Extracted rules (all that the video gives)
1. **HTF, 4H:** trend direction from structure. A break of structure (BOS) must be a candle-body close beyond the last swing.
2. **MTF, 1H/15m:**
   - The current internal direction. A "market shift" can run against the 4H, and he trades with it.
   - The point of interest (POI): a supply/demand zone or order block, meaning the last opposite candle before the impulse that made the BOS.
   - Buy demand in discount, sell supply in premium.
3. **LTF, 5m/1m:** confirmation, i.e. a BOS in the trade's direction after the zone is touched.
4. Minimum RR 1:2, set and forget. Trade around the London and New York opens.

## Mechanical test (NQ 1m, 2021–2026, cost 1 pt; `supply_demand.py`)
| Variant | Trades | Win% | PF | Dev PF (≤2023) | Holdout PF (≥2024) |
|---|---|---|---|---|---|
| 1H direction + zone + 5m BOS, 2R | 94 | 33.0 | 0.93 | 0.99 | 0.82 |
| + 4H trend agrees | 29 | 27.6 | 0.75 | 0.74 | 0.79 |
| No cost | 94 | 33.0 | 0.95 | 1.02 | 0.84 |
| RR 3 | 92 | 25.0 | 0.90 | 1.07 | 0.67 |
| RR 1.5 | 96 | 39.6 | 0.88 | 0.75 | 1.15 |
| **Random direction, same entries (10 seeds)** | 94 | — | **1.01** (0.55–1.38) | | |

**Verdict:** no edge. This version is worse than flipping a coin at the same moments, and adding the 4H filter makes it worse still. The sample is small (about 16 trades a year), so the random range is wide; even so, nothing here beats random.

**Limits:**
- The zone definition and "premium/discount" are my coding; his eye picks zones differently.
- The data is CFD, not futures.

**What is worth keeping:** the psychology part, which matches desk rules we already have:
- fixed risk per trade,
- no rule-breaking,
- MFE tracking in the journal,
- the question "would I enter this now?" before moving a stop.
