# Order-flow playbook on gold futures: 1m and 5m, one year

**Data:** Binance XAUUSDT perpetual futures 1m klines, 2025-12-11 → 2026-11-30 (510,715 bars). The taker buy volume gives the **real aggressor delta**.
- Out-of-market check: PAXGUSDT perpetual (a thin market).

**Method:**
- Session = UTC day; CVD and VWAP reset each session.
- Entry at the signal bar's close. Stop beyond the signal extreme (minimum 0.5 ATR14). 2R target. Max hold 60 bars.
- Dev = Dec–May, holdout = Jun–Nov. Random-direction baseline at the same entries (20–50 seeds).
- Costs: none / CME-like 0.005% / Binance 0.04% round trip.

Script: `gold_orderflow.py`.

## The 6 classic order-flow rules
| | Rule |
|---|---|
| OF1 CVD divergence | Higher high with a lower CVD → fade |
| OF2 Absorption | 20-bar high, volume z>2, buying delta z>1.5, yet the bar closes in its lower half → short |
| OF3 Exhaustion | Close beyond VWAP ± 2σ with delta z>2.5, then no new extreme on the next bar → fade |
| OF4 Initiative breakout | Break of the 60-bar range with delta z>2 and a strong close → follow |
| OF5 VWAP delta pullback | Session held above VWAP, pullback touches VWAP, green bar with delta z>1.5 → long (mirror) |
| OF6 Trapped traders | Breakout with big delta, back inside the range within 3 bars → fade |

## Results, PF (CME-like cost; random = same entries, no cost)
| | 1m | random 1m | 5m | random 5m |
|---|---|---|---|---|
| OF1 | 0.90 (n=10,064) | 1.06 | 0.96 | 0.99 |
| OF2 | 0.91 | 1.05 | 0.98 | 0.99 |
| OF3 | 1.01 (1.29 with no cost) | 1.16 (p95 1.25) | 1.05 | 1.13 |
| OF4 | 0.81 | 1.08 | 0.90 | 0.98 |
| OF5 | 0.92 (n=51) | 1.14 | **2.47 (n=22)** | 1.34 (p95 2.04) |
| OF6 | 0.91 | 1.02 | 0.90 | 1.02 |

At Binance retail fees (0.04%), every model is between 0.23 and 0.54 on 1m and 5m. On these timeframes the stop is 0.05–0.15% of price, so **costs decide everything**.

## OF5 deep-dive (the only survivor)
- **XAU 5m:** all 12 parameter variants (trend window 12/20/30/48 × delta z 1/1.5/2) have PF 1.27–4.68. Samples are 8–78 trades a year.
- **Against 50 random seeds:** w=12 gives 1.29 vs p95 1.27; w=20 gives 1.99 vs 1.83; w=30 gives 2.47 vs 1.86.
- **Neighbouring timeframes:** 3m 0.74–1.00 (dead), 10m 0.54–1.20, 15m 1.32–1.60 (at the random p95).
- **PAXG 5m:** 0.55–2.02, mostly below 1. PAXG 1m: 0.77–1.24.

## Verdict
- On gold 1m and 5m, 5 of the 6 textbook order-flow rules are random or worse. That is true even with real delta and even before costs.
- OF5 (VWAP pullback confirmed by delta) shows a consistent plateau on 5m.
  - But it is isolated to that one timeframe, it fails on PAXG, and it has about 20–80 trades a year.
  - That pattern is more likely luck than a proven edge.
- **Not adopted.** Candidate for observation only: OF5, 5m, w=20, delta z>1.5.
  - Re-evaluate after 50 or more forward trades, and on CME GC data if it becomes available.
