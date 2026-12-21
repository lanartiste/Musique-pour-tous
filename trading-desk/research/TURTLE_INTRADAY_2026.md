# Turtle on 5m and 15m — Gold and Bitcoin, 2026

Data: Binance public archive (data.binance.vision), 5-minute bars 2026-01-01 → 2026-12-20, 101,952 bars per market.
Gold = PAXGUSDT (token backed 1:1 by physical gold; tracks the gold price, trades 24/7, noisier intraday than XAUUSD).
Bitcoin = BTCUSDT. 15m bars are built from the 5m bars. Script: `turtle_intraday.py`, full table: `turtle_intraday_2026.csv`.

Two ways to read "Turtle on 5 minutes":
- **V1 — daily levels** (what the video does): 20-day high / 10-day low / 2×ATR(20 days), executed on 5m or 15m bars.
- **V2 — bar levels**: the same numbers counted in chart bars (20-bar high on 5m = the last 100 minutes).

Cost per side (commission + spread + slippage): 0% (theory), 0.02% (very cheap), 0.05% (normal retail).
Buy & hold 2026: Gold (PAXG) −15.8% · Bitcoin −47.0%.

## V1 — the video's rules (daily levels)

| Market | TF | Trades | Win | PF | Avg R | Return (1% risk) | Max DD |
|---|---|---|---|---|---|---|---|
| Gold | 5m = 15m | 6 | 17% | 0.47–0.49 | −0.24 | −1.5% | 2.7% |
| Bitcoin | 5m = 15m | 5 | 60% | 4.30–4.50 | +0.87 | +4.3% | 0.4% |

5m and 15m give identical results: the levels are daily, the chart timeframe only changes how precisely the fill is seen.
5–6 trades in a year is far too few to conclude anything on one asset alone. Costs barely matter (the stop is 4–6% away).

## V2 — rules counted in bars (real intraday trading)

| Market | TF | Trades | PF at 0% | PF at 0.02% | PF at 0.05% | Median stop | Return at 0.02% |
|---|---|---|---|---|---|---|---|
| Gold | 5m | 2,878 | 1.06 | 0.65 | 0.37 | 0.13% | −100% |
| Gold | 15m | 933 | 1.02 | 0.78 | 0.56 | 0.27% | −88.5% |
| Bitcoin | 5m | 2,567 | 0.99 | 0.76 | 0.54 | 0.26% | −98.8% |
| Bitcoin | 15m | 863 | 0.84 | 0.73 | 0.60 | 0.50% | −73.2% |

Even with zero costs the edge is ~nil (PF 0.84–1.06). With any realistic cost the account is wiped out:
on 5m gold the stop is 0.13% away and a 0.02% cost per side eats ~0.3R on every trade, ~10 trades a day.

## Verdict
- The video's strategy is a **daily** strategy. Its 5m indicator only shows daily levels on a finer chart.
- Turtle counted in 5m/15m bars has no edge in 2026 on gold or Bitcoin, and costs make it a guaranteed loss.
- Desk decision: Strategy B stays on daily levels. No 5m/15m version.
