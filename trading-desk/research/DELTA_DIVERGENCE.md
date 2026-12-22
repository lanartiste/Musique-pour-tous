# Delta / CVD divergence family: futures with real aggressor delta

**Data:** Binance USDⓈ-M perpetual futures 1m klines, 2021-01 → 2026-11. The taker buy volume gives the real aggressor delta.
- BTCUSDT was used for design.
- **ETHUSDT was used as the out-of-market check.**

**Method:**
- CVD resets every UTC day. Swings are 3-bar fractals, confirmed 3 bars later (no look-ahead).
- Entry at the close of the confirmation bar. Stop beyond the swing + 0.05%. Target 2R. Max hold 48 bars.
- Same entries with a random direction as the baseline. Dev ≤2023, holdout ≥2024.

Script: `delta_divergence.py`. Indicator: `trading-desk/cvd_divergence.pine` (validated on TradingView: no errors, no warnings).

## Models
| | Rule |
|---|---|
| M1 classic | A higher swing high with a lower CVD → short (and the mirror) |
| M2 classic + location | M1, and the swing is above the previous day's high or VWAP + 2σ |
| M3 hidden | In a trend: a higher low with a lower CVD → long with the trend |
| M4 bar vs delta | A 20-bar high on a green bar with a delta z-score below −2 → short |
| M5 confirmation (control) | The CVD confirms the new high → long (momentum) |

## Results (PF at 0.02% round-trip cost)
| TF | M1 | M2 | M3 | M4 | M5 | Random |
|---|---|---|---|---|---|---|
| BTC 5m | 0.85 | 0.84 | 0.87 | 0.83 | 0.82 | 0.78–0.89 |
| BTC 15m | **1.04** | 1.02 | 0.93 | 0.20 | 0.83 | 0.94 [0.89–0.99] |
| BTC 30m | 0.99 | 0.96 | | | | 0.93 (p95 0.99) |
| **BTC 1h** | **1.17** (dev 1.18 / hold 1.17) | **1.18** | | | | M1 0.99 (p95 1.12) · M2 0.96 (max 1.13) |
| BTC 2h | 1.41 (n=182, dev 1.04 / hold 1.77) | 1.46 | | | | 1.10 (p95 1.32) |
| **ETH 1h (out-of-market)** | **0.95** | **0.99** | | | | M1 0.91 (p95 1.01) · M2 1.01 |
| ETH 30m | 1.02 | 1.05 | | | | p95 1.04 / 1.05 |

BTC 1h M1 by year: 2021 1.05 · 2022 1.31 · 2023 1.23 · 2024 1.28 · 2025 1.18 · 2026 1.01. At 0.06% cost: 1.08.

## Verdict
- **The classic CVD divergence on BTC 1h–2h** beats random in both dev and holdout. It is the best result of the whole video series.
- **It does not replicate on ETH.**
- The timeframe profile is not monotonic: 30m falls back to random.
- That points to a BTC-specific or chance result, not a general law of delta. **Not adopted.**
- The bar-vs-delta model (M4) and hidden divergence (M3) have no edge. Momentum confirmation (M5) is barely above random before costs.

**Paper / observation only:**
- Use `cvd_divergence.pine` on BTC 1h. The Pine version approximates delta from 1m up/down volume, not true aggressor flow.
- Promote only if a forward sample of at least 50 trades sits inside the backtest's range **and** another market starts to agree.
- Not tested: CME futures (no free tick delta) and the order book.
