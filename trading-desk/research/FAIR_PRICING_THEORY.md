# Fair Pricing Theory (JJ Simon / Chart Fanatics): rules, backtest, indicator, bot

**Source:** Chart Fanatics episode with JJ Simon (1h42m; "$1.5M+ in payouts on prop firms").
**Date:** 2026-12-21.
**Data:** Nasdaq-100 1m (histdata NSXUSD), 2021-01 → 2026-11-13, about 1.97M bars, New York time.
The CFD is close to NQ in points.

## 1. Rules, word for word (with the time in the video)

### Market and timeframe
- NQ (Nasdaq futures) only. The 1m chart for everything (05:52). The 5m is used only for HTF bias.
- The first **90 minutes** of each session: New York 9:30, New York PM 14:00, Asia, London (12:02, 39:57).
- Candle close only. No entry in the middle of a candle (18:32, 01:10:50).

### Fair price (FP)
- Normal day: FP = **the 9:30 open price** (03:43).
- On an 8:30 "red folder" news day (CPI, PPI...), FP = **the pre-news price** (13:07–14:08, 01:02:05).
  - If the open itself comes back to the pre-news price, the open is ignored and the pre-news price stays.
- On unexpected news (a tweet, a speech): FP = **the last consolidation after the move** (14:44). This is discretionary.
- After 11:00, 9:30 is no longer a target (41:00).

### Trade 1: opening-candle continuation (03:54–04:49)
- Direction = the opening candle's color, on the condition that it **breaks the structure of the previous candles**.
- It must agree with the HTF bias, defined as the opposite of the move over the previous 6–12 hours.
- **SL 25 pts / TP 38 pts.** If the opening candle is more than 25 pts, use SL 50 / TP 76 with half the contracts.
- Only within the first 5 minutes (01:27:14).

### Reversions toward FP (04:54–07:05)
- **Displacement:**
  - The previous candle is the opposite color.
  - Current body > previous body.
  - Close beyond the previous candle's wick (below its low for a short).
- **Break of structure (BOS):**
  - A swing (3-candle fractal) is set.
  - A candle closes beyond it. BOS is stronger than displacement.
- He enters only when **at least 80%** of the target lies between price and FP (01:19:14).
- **Evals:** static **25/38** always ($500 / $760 on 1 NQ).
- **Funded:** TP set by what the account needs (25/50/75/100...). SL is "random", from 25 to 75.
- **Stop after 3 losses in a row** in a session (39:57).
- Never a stop under 25 pts in New York (01:09:54).

### The prop-firm side (the real core of the video)
- **Pass rate** = how many evals out of 100 pass. Cost of one funded account = $100 ÷ pass rate.
- The strategy pays only if the EV of a funded account (payouts) is greater than that cost.
- He says "high risk, high reward", 45 accounts, $400k spent for $1.5M in payouts.

## 2. What could not be turned into code (discretionary)
- Moving FP after "unexpected news", and "a wick rejecting longs" as an entry (01:18:17).
- "Adapting fair price if trades are losing" (32:36). He admits this turns the system from mechanical into discretionary.
- Choosing the TP by the "dashboard" for each funded account.

The backtest is therefore **the mechanical version as he describes it on the whiteboard**, not his live discretion.

## 3. Results: New York 9:30–11:00, eval 25/38

| | Trades | Win% | PF, no cost | PF, 1 pt cost | PF 2021–23 | PF 2024–26 |
|---|---|---|---|---|---|---|
| **All** | 5495 | 37.8 | 0.92 | 0.86 | 0.78 | 0.92 |
| Opening continuation | 559 | 39.5 | 0.92 | 0.88 | 0.83 | 0.93 |
| Displacement | 3230 | 37.0 | 0.89 | 0.84 | 0.77 | 0.89 |
| BOS | 1706 | 38.6 | 0.96 | 0.89 | 0.79 | 0.99 |
| News days ("A+") | 871 | 33.6 | 0.77 | 0.72 | 0.64 | 0.82 |
| **Random direction, same times** | 6235 | 40.3 | 1.02 | 0.96 | 1.01 | 0.91 |

- Breakeven win rate at 25/38 is **39.7%**. The strategy wins 37.8%.
- **The FP direction is worse than a coin flip at the same times.** The news reversions, which he calls his strongest setup, are the worst.

Other checks (all at 1 pt cost):
- **Other sessions** (Asia 18:00/20:00, London 3:00, NY PM 14:00, stops scaled to volatility): PF 0.91–0.99, and never better than random.
- **Stop/target grid:** 25/25, 25/50, 25/100, 37.5/57, 50/50 and 50/76 all come out at PF 0.85–0.93.
- **Funded mode** (TP = FP): PF 0.92. With SL 50 it is 0.99.
- **Loss rule:** with 2, 3 or no limit, PF stays at 0.87–0.90.
- **By year:**

  | Year | PF |
  |---|---|
  | 2021 | 1.00 |
  | 2022 | 0.74 |
  | 2023 | 0.62 |
  | 2024 | 0.88 |
  | 2025 | 0.92 |
  | 2026 | 0.96 |

## 4. Prop-firm simulation (his own method)
- **Account:** 50k eval, target +$3,000, trailing drawdown $2,000, 50% consistency rule, 1 NQ, 25/38.
- **Runs:** an eval starts every 3 days, 406 evals in total.

| | Pass rate | Cost of one funded account ($100 eval) |
|---|---|---|
| FPT 25/38 | **15.5%** | $645 |
| FPT 50/76, half size | 15.9% | $629 |
| Random direction (10 seeds) | **19.4%** (17.2–20.4) | $515 |

The prop rules give anyone a pass rate near 20%, even someone flipping a coin. FPT lowers it.

## 5. Verdict
- **Not adopted** for the desk, and **no bot on real money**. The mechanical rules have no edge on 6 years of data, and are worse than random direction.
- What JJ did (if it is real) rests on (a) discretion that is not in the rules, and (b) the structure of prop firms: drawdown is "free", payouts beat eval costs, and there are 45 accounts. The second is not a market edge. It changes with each firm's rules.
- Survivorship bias: we see the one who won $1.5M, not the thousands who spent $400k and got nothing.

## 6. Files
- `research/fpt.py`: the backtest. `sweep.py`: sessions, grid and years. `prop.py`: prop simulation. `fpt_results.txt`: summary.
- `fair_pricing_theory.pine`: a TradingView strategy.
  - It draws FP and the signals and sends JSON webhook alerts.
  - It has not yet been validated on TradingView: the quota ran out.
- `bots/fpt_bot.py`: a bar-by-bar engine plus a paper broker.
  - The replay matches the backtest: 2024 win 37.0% / PF 0.83, 2025 38.7% / 0.91.
  - It sends no real orders. A broker adapter replaces `PaperBroker` only if a forward test proves an edge.
