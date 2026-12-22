# "Order Flow VWAP Deviation" (video: Quant builds an order-flow indicator for TradingView)

## What the video says
**Setup** (Bookmap clip on ES/NQ 15m/5m):
1. Price extends to session VWAP ± 2σ.
2. It runs the stops above or below a session pivot high or low.
3. Aggressive opposite flow appears (an iceberg on Bookmap; on TradingView, a high-volume profile row, 1.6×–5× average, with the B/S side).
4. An engulfing 5m bar with above-average volume triggers the trade.
5. The target is the rotation back to VWAP.

**The video itself shows no backtest**, only 2 hand-picked NQ examples.

## Test
**Data:** Binance perp futures 5m with real taker delta.
- Gold (XAUUSDT): 2025-12 → 2026-11.
- BTC and ETH: 2024-01 → 2026-11.

**Method:**
- Stop beyond the sweep extreme. Target is VWAP, or 2R as an alternative.
- Cost 0.005%. 30-seed random-direction baseline at the same entries.

Scripts: `orderflow_vwap_deviation.py` (profile version) and `orderflow_vwap_deviation_bar.py` (bar version).

### A. Profile version (high-volume row at the swept extreme + B/S side)
It almost never triggers: gold 4 trades a year, BTC 0 in 3 years, ETH 3. **It cannot be traded or evaluated.**
- At a session extreme the profile row is normally thin, so the two conditions contradict each other.

### B. Bar version (band + sweep + engulfing with volume ≥ 1.6× the 20-bar average + delta agrees)
| | n | PF → VWAP | random p95 | PF 2R | random p95 |
|---|---|---|---|---|---|
| BTC 3y | 156 | 1.33 | 1.48 | 1.27 | 1.25 |
| BTC, delta filter removed | 211 | 1.33 | 1.30 | 1.30 | 1.26 |
| ETH 3y | 131 | 1.04 | 1.41 | 1.06 | 1.33 |
| Gold 1y | 38 | 1.12 | 1.42 | 1.00 | 1.39 |

Ablation:
- Without the ±2σ band, or with any reversal bar instead of an engulfing → random everywhere.
- **The delta ("order flow") filter adds nothing:** BTC is 1.33 with or without it.

## Verdict
- No robust edge.
- BTC sits at the edge of the random range. ETH and gold are random. The order-flow component adds no information beyond bar volume.
- **Not adopted.**

The indicator `trading-desk/orderflow_vwap_deviation.pine` rebuilds the video's tool (VWAP bands, sweep dots, session profile with x-avg and B/S, L/S markers). Validated on TradingView: no errors, no warnings. **For visual study only.**
