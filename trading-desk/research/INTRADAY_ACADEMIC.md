# Best futures day-trading strategy (≤ 2 trades/day): evidence-based candidates

**The request:** the "best and most successful" futures strategy for NinjaTrader, with 2 trades a day.

**The approach:** use published research instead of guru videos. Take three intraday strategies from peer-reviewed or working papers, then test each one the desk way:
- the same entry times with a random direction as the baseline,
- a dev period (≤2023) and a holdout period (≥2024),
- explicit costs,
- **a second market** that was never used for design.

**Data and costs:** histdata 1m CFD data for NQ (NSXUSD) and the S&P 500 (SPXUSD), 2021-01 → 2026-11. Costs are 1 NQ point and 0.35 S&P point per round trip. Script: `intraday_academic.py`.

## Candidates
1. **ORB5** (Zarattini & Aziz 2023, "Can Day Trading Really Be Profitable?")
   - The first 5m candle of the session gives the direction.
   - The stop is the other end of that candle.
   - Exit at 10R or at the close.
2. **MOM** (Gao, Han, Li & Zhou 2018, JFE, "Market intraday momentum")
   - The return from the previous close to 10:00 gives the direction of the 15:30–16:00 trade.
3. **NOISE** (Zarattini, Aziz & Barbon 2024, "Beat the Market: An Effective Intraday Momentum Strategy")
   - Bands = open (or previous close) × (1 ± the 14-day average absolute move at that minute).
   - Checks at :00 and :30. A close outside the band is an entry in that direction.
   - Trailing stop = band or VWAP. Exit at the close. Max 2 entries a day.

## Results
| Strategy | NQ PF | NQ random | S&P PF | S&P random | NQ dev / hold | S&P dev / hold |
|---|---|---|---|---|---|---|
| ORB5 10R | 1.04 | 0.97 [0.81–1.12] | 0.90 | 0.93 | 1.00 / 1.07 | 0.94 / 0.86 |
| ORB5 EOD exit | 1.09 | | 0.98 | | 1.07 / 1.11 | 1.00 / 0.96 |
| MOM | 0.92 | 0.98 | 0.91 | 0.90 | 1.06 / 0.82 | 1.02 / 0.82 |
| **NOISE, 2/day** | **1.26** (Sharpe 1.34) | 1.10, 50 seeds: p95 1.25, **p ≈ 0.04** | **1.15** (Sharpe 0.80) | 0.99 [0.86–1.11] | 1.48 / 1.12 | 1.52 / 0.92 |
| NOISE, 1/day | 1.12 | | 1.08 | | 1.25 / 1.03 | 1.35 / 0.92 |

NOISE by year:

| Market | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| NQ | 1.51 | 1.55 | 1.28 | 1.47 | 1.06 | **0.95** |
| S&P | 1.35 | 1.62 | 1.51 | 0.86 | 1.20 | **0.73** |

## Verdict
- **NOISE is the only candidate that beats random on both markets.** It is the first strategy in this research series to do so, but the evidence is modest:
  - p ≈ 0.04 on NQ.
  - It is weaker since 2024 and negative in 2026 on both markets. The edge may be getting crowded since the paper became public.
- **ORB and MOM:** no edge after costs.
- **Desk decision:** NOISE goes to **NinjaTrader Sim (paper) forward test only**, via `trading-desk/ninjatrader/NoiseAreaMomentum.cs`:
  - NQ/MNQ, 1 Minute, RTH template, 1 contract.
  - Promote only if 3+ months of forward results sit inside the backtest's range.
- **Known differences from the backtest:**
  - The backtest used TWAP (the CFD data has no volume). NinjaTrader uses real VWAP.
  - CFD vs futures prices.
  - The NinjaScript has not been compiled here; compile it in NinjaTrader and run Strategy Analyzer first.
