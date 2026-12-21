# Value Area Re-entry (Fabio Valentini / LuxAlgo): test report

**Source:** the video "I Turned A 4x World Cup Traders Strategy Into An Indicator" (LuxAlgo).
**Date:** 2026-12-21. **Script:** `va_reentry.py`. **Results:** `va_reentry.csv`.

## The rules as the video states them

1. Build the **previous day's volume profile** and take its POC, VAH and VAL (VA = 70%, or 50% as an option).
2. Price closes **outside** the VA, below VAL or above VAH, with **declining** volume.
3. Within **5 bars**, a candle closes **back inside** the area with **higher** volume than the previous bar. Engulfing is optional.
4. **Entry:** at that candle's close. **Stop:** beyond the excursion extreme. **Target:** the far edge of the VA (VAH for a long), or 2R.
5. Timeframes: 15m and 30m. Shorts mirror the longs.

## What we tested

- **Data:** Binance 5m bars, 2023-01 → 2026-12-20 (~417k bars per asset).
  - **BTCUSDT**: the main test.
  - **PAXGUSDT** for gold: indicative only, because its volume is tiny and its volume profile is not reliable.
- **Variants (48 per asset):** VA 70% and 50% × 5m, 15m and 30m × engulfing on or off × target VAH or 2R × cost 0% or 0.05% per side.
- **Out-of-sample split:** dev 2023–24 and holdout 2025–26.
- **Exit:** end of the UTC day at the latest. If a bar hits both the stop and the target, the stop counts.

## Results: Bitcoin, the main test

| Variant | Trades | Win% | PF, no cost | PF with 0.05% | Holdout PF (cost) |
|---|---|---|---|---|---|
| 70% / 15m / VAH (the video's version) | 1639 | 36 | 0.92 | 0.66 | 0.64 |
| 70% / 30m / engulf / 2R (best) | 889 | 39 | 1.01 | 0.78 | 0.76 |
| 50% / 30m / engulf / 2R | 887 | 39 | 1.05 | 0.81 | 0.82 |
| 70% / 5m / 2R | 2656 | 36 | 1.05 | 0.67 | 0.69 |

- **None of the 48 variants reaches PF 1 after costs.** The best is 0.81.
- Before costs, PF sits between 0.86 and 1.05. That is a coin flip.
- With costs, most variants lose **85–100%** of the account over 4 years, because the trade frequency is high and the stops are tight.

## Results: gold (PAXG, indicative)

- Worse still: PF 0.6–0.8 before costs and 0.2–0.5 after.
- The volume is too thin to build a meaningful profile, so it is not an honest test of gold. It confirms nothing in the strategy's favor either.

## Why the gap with "a world champion's strategy"

1. **Fabio trades order flow, not candles.** The presenter says so: Fabio reads the footprint (absorption, aggressive buyers and sellers). The indicator is a **visual approximation**. It reads total candle volume, not who bought and who sold.
2. **The video shows no backtest.** Only selected replays, which is survivorship bias in visual form.
3. **The Robbins Cup measures one year with a small account.** It measures the trader (discretion, reading context, cutting losers fast) more than the rules.
4. **The market is different.** Fabio trades ES/NQ futures with a defined session (18:00 ET). We tested BTC with a UTC day. We have no ES/NQ data, and the TradingView quota is exhausted, so this point is still open.

## Desk decision

- **Rejected as a mechanical strategy for the desk.** It does not pass our rule (PF > 1 in dev and holdout after costs).
- The only thing we can say favorably is that the "value area" idea is not harmful as a **context map**: knowing where VAH, VAL and POC sit can help the dop position a stop. That is not an entry system.
- The way back in, if we ever want to: real order-flow data (bid/ask delta) on ES/NQ futures, then a new test. Without that data the idea cannot be measured.

The desk keeps **daily Turtle on gold + BTC** (see `TURTLE_TIMEFRAME_DECISION.md`).
