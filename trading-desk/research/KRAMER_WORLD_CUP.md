# Video 6: Chris Kramer, Robbins World Cup (micro day-trading, +100% in July)

## Rules extracted (with video timestamps)
1. **Environment** (pre-market, 8:09–14:20)
   - 1H/4H structure (higher highs/lows) gives a value-up or value-down structure. Trade with it only.
   - GEX regime (naive GEX, QQQ/NDX): negative gamma means more volatility and squeezes; positive gamma means failed breakouts. He also notes the call wall, put wall and gamma flip.
2. **Location** (14:35–17:10, 25:07–27:34)
   - Discount = Fibonacci **0.705 / 0.788 / 0.886** of the last swing low → swing high.
   - The zone must be **outside (below) the value area** (and above it for shorts).
   - An internal swing or sweep before entering the zone.
   - Price beyond **0.886 → no trade**.
3. **Confirmation** (17:48–21:00, 28:03–29:50), on MNQ 5m footprint (bid×ask, delta, 400% imbalances):
   - Sellers aggressive at the wick (negative delta, POC at the extreme) and the candle closes bullish (absorption).
   - Then the next candle pulls back, sellers try again and **fail higher**, and price flips bullish → long.
4. **Stop and targets**
   - Stop beyond the failed sellers.
   - Target a swing high, the POC or a call wall, with a trailing stop. Typical result 1.5–2R.
   - Cut or breakeven if buyers fail to reclaim the value area.
5. **Session and rules**
   - First 90 minutes of New York only.
   - A volume floor of 20k MNQ contracts per 5m bar.
   - 0–2 trades a day; stop after 2 losses in a row; hard shut-off time.
6. **Claimed stats:** win rate 60–65%, PF about 1.8, 1.5R. He says 1.5R suits prop firms ($2k drawdown vs $3k target).

## Mechanical test (`kramer_worldcup.py`)
Coded: 1H structure, fib 0.705–0.886 zone, previous RTH value area (TPO on NQ, volume on BTC), absorption bar + failed retest, entries 09:30–11:00, max 2 trades a day, 2-loss stop, 1m exits.

**NQ 1m 2021–2026 (CFD, no volume, cost 1 pt)**

| Variant | n | Win% | PF | Dev ≤2023 | Hold ≥2024 |
|---|---|---|---|---|---|
| 1.5R, zone below VA | 97 | 46.4 | 1.19 | 1.58 | **0.80** |
| 2R, zone below VA | 96 | 35.4 | 1.01 | 1.19 | 0.80 |
| Swing-high target | 82 | 28.0 | 1.18 | 1.39 | 0.93 |
| No VA filter | 428 | 38.3 | 0.84 | 0.96 | 0.73 |
| Random direction (same entries) | | | 1.06 [0.84–1.33] / 0.95 | | |

**BTCUSDT perp 1m 2021–2026, real taker buy/sell delta (Binance), cost 0.01%**

| Variant | n | Win% | PF | Dev | Hold |
|---|---|---|---|---|---|
| 1.5R, zone below VA | 110 | 36.4 | 0.77 | 0.69 | 0.87 |
| 1.5R + delta<0 absorption, no VA | 184 | 43.5 | 1.01 | 0.87 | 1.20 |
| 1.5R + delta + wick, no VA | 137 | 43.8 | 1.03 | 0.92 | 1.19 |
| Random direction (delta, no VA) | | | 0.95 [0.80–1.08] | | |

By year (delta version): 2021 0.69 · 2022 0.81 · 2023 1.07 · 2024 0.77 · 2025 1.12 · 2026 1.75. The first 6-month BTC run (PF 1.87, n=19) was this 2026 stretch only.

## Verdict
- **No stable edge in the codable part.**
  - NQ worked in 2021–2023 and decayed after.
  - BTC with real delta is about breakeven and inside the random range.
  - The claimed 60–65% win rate is not reproduced; we get about 43%.
- **Not tested:**
  - GEX (no options data).
  - True per-price footprint and 400% imbalances (only per-minute delta).
  - The 20k volume floor (CFD has no volume).
  - His live read of "effort vs result", which he himself calls the discretionary core.
- **Worth keeping:**
  - A+/B/C sessions (cut the C sessions).
  - The 2-loss stop and hard shut-off time.
  - Rules must have an action attached.

  These line up with the desk rules.
