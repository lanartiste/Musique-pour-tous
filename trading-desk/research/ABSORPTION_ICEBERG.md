# Absorption / iceberg buyers (Kenneth Baggett): test on Bitcoin order flow

**Source:** a 5-minute clip of one live trade on ES 1m, filmed with an order-flow tool (footprint, order-book heatmap, CVD, DOM).
**Result shown:** +$691.
**Date:** 2026-12-21.

## What he does (from the video)
1. **Location:** the session POC, an area where buyers absorbed several times ("same area").
2. **Absorption / trapped sellers:**
   - Heavy aggressive selling into the area while price does not fall: limit buyers and icebergs absorb it.
   - "A candle moving down but aggression pushing up": delta / CVD turns positive.
3. **The sellers pull their orders** from the book ("they removed their look"). Entry long.
4. **Stop** below the low (2.25 pts on ES). **Target** the next imbalance / high-volume node (+5.25 pts, about 2.3R).

## What we could test
- **Data:** Binance BTCUSDT perp tick trades with the aggressor side (`is_buyer_maker`), June 2026 → 2026-12-19. That is 290,853 one-minute bars built from about 200 million trades.
- **What it captures:** delta, aggressive selling at the bar low, the session POC, and "the level held, then the delta turned".
- **What is missing:** the order book itself (icebergs that refill, pulled orders). That needs L2/MBO data, which is not free. **The test covers only half of what he reads.**

## Rules coded
**Absorption bar**
- Aggressive selling ≥ 2× the 60-bar median.
- ≥ 30% of it printed in the bottom 0.02% of the bar.
- Negative delta.
- Close in the top 60% of the bar.

**Confirmation and trade**
- Within 3 bars: no new low, then a green bar with positive delta. Entry at its close.
- Stop below the absorption low.
- Target 2.3R. Maximum hold 60 minutes.
- Shorts are the mirror.

## Results
| | Trades | Win% | PF, no cost | PF, 0.01% cost (≈ ES) | PF, 0.04% (BTC maker) |
|---|---|---|---|---|---|
| Absorption | 5162 | 33.6 | 1.09 | 0.85 | 0.45 |
| Absorption near POC | 5023 | 33.5 | 1.09 | 0.85 | 0.44 |
| **Random direction, same times** | 5121 | 33.7 | **1.09** | 0.86 (10 seeds: 0.82–0.87) | 0.45 |

Other variants (all at 0.01% cost):

| Variant | PF |
|---|---|
| Absorption threshold k = 1.5, RR 1 | 0.73 |
| k = 1.5, RR 2.3 | 0.86 |
| k = 3, RR 1 | 0.72 |
| k = 3, RR 2.3 | 0.85 |
| Stricter absorption (50% at the low, close in top 40%) | 0.84 |

**The aggressive-flow signal carries no directional information:** it is identical to random direction.
Stops are tiny (0.087% ≈ $65 on BTC), so costs eat everything.

## Verdict
- Not adopted.
- The order-book part (icebergs, pulled orders) is still untested for lack of data. The executed-flow part shows no edge on 6.5 months of BTC.
- A single filmed winning trade is not evidence.
