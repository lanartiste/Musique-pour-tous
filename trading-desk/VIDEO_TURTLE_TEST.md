# Video test: "He turned $400 into $200M" — Turtle Breakout

## Rules as stated in the video
- Long only. Entry: price breaks the highest high of the last 20 days (stop order).
- Exit, whichever comes first: fixed stop at entry − 2 × ATR(20) (never moves) · trailing stop at the 10-day low.
- Risk: 2% of the high-water-mark equity per trade. No pyramiding.
- Assets: S&P 500, Nasdaq, gold, silver, Bitcoin. Video claims (~2015–2026, 5-asset portfolio):
  +27.3%/yr, max DD 37.6%, PF 1.88, Bitcoin PF 3.01.

Code: `trading-desk/turtle_breakout_video.pine` (daily, overnight version).

## Our replication — 2015-01-01 → 2026-12-18, each asset alone, $100k, no leverage, 0.02% commission + slippage

| Asset | Trades | Win | Profit Factor | Net | Max DD | Buy & Hold |
|---|---|---|---|---|---|---|
| SPY | 74 | 54% | **2.41** | +78.6% | 6.1% | +252% |
| QQQ | 87 | 51% | **1.67** | +53.3% | 8.5% | +548% |
| Gold (XAUUSD) | 90 | 54% | **1.89** | +64.3% | 10.5% | +198% |
| Silver (XAGUSD) | 73 | 38% | **1.39** | +31.3% | 19.8% | +153% |
| Bitcoin (BTCUSD) | 82 | 50% | **3.66** | +1023% | 12.0% | +16,610% |

## Verdict
- **The rules are real and they replicate.** All five assets are profitable, Bitcoin has by far the best PF, same as the video.
- **The 27%/yr comes from three things together:** Bitcoin (one asset makes most of the money), 5 assets open at once
  (up to 10% of the account at risk simultaneously), and leverage (CFD account). Without Bitcoin, each asset alone gives
  roughly 3–6%/yr. That explains the video's 37.6% drawdown vs 6–20% per asset here.
- **Hindsight bias:** the 5 assets are the ones that rose most over 2015–2026. On EURUSD / GBPUSD (no upward drift)
  the same family of rules lost 19% and 35% (see STRATEGY.md). The edge is "long breakouts on assets that drift up",
  and nobody knows in advance which assets will drift up for the next 10 years.
- **Buy & hold beat it on every asset** in raw return. The value is the much smaller drawdown and the time out of the market.
- The intraday version (close at 16:30 NY, reopen at 18:00) is about CFD swap fees. It cannot be checked on daily bars
  and does not apply to ETFs.

## Fit with the Silence Desk
It is the opposite of our RSI(2) strategy: RSI(2) buys fear inside a trend, Turtle buys strength when a trend starts.
They fire in different regimes. Example: QQQ, 2026-12-18 — RSI(2) is out (below SMA200), Turtle bought the 20-day
breakout at 676.50 and is in a trade now.
