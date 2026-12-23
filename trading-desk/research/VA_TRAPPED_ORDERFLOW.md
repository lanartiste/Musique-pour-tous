# Value Area + trapped/absorbed aggressor: the DeepCharts / Bookmap video series (7 clips)

## What the clips say
Five of the seven clips are by the same trader (ES, New York open, DeepCharts). The other two are a Bookmap glossary and a settings walkthrough. The method:
1. **Context:** the prior session value area (and the pre-market one). Price above, below or inside it sets the bias.
2. **Location:** only the prior session's VAH, POC and VAL ("three locations per day").
3. **Confirmation (order flow):** aggressive sellers hit the level (big red delta, "red bubbles") but do not push price down (trapped or absorbed). Then buyers step in and push price up → long. Stop at the lows, target the highs. Mirror for shorts.
   - Bookmap terms: *exhaustion* = shrinking bubbles near the level; *absorption* = big bubbles, no move.

No backtest is shown, only P&L screenshots ("this in December…").

## Mechanical version
- **Trap bar:** touches the level (± 0.25 ATR), delta z ≤ −1.5, and the bar is green or closes in its upper half.
- **Push bar:** within 3 bars, delta z ≥ +1 and a close above the trap bar's high → enter at the close.
- **Exits:** stop below the lows. Target 2R, or the next profile level.
- **Limits:** at most 2 trades a day.
- **Bias filter:** price opening above the prior VA allows longs only; below allows shorts only; inside allows both.

## Results
**Real taker delta, 5m** (`va_trapped_orderflow.py`; 0.02% cost; 30-seed random-direction baseline at the same entries):

| Market | Variant | n | PF | Random mean / p95 |
|---|---|---|---|---|
| BTC perp 2024–26 | video rules, 2R | 192 | 0.98 | 0.98 / 1.16 |
| ETH perp 2024–26 | video rules, 2R | 220 | 1.04 | 0.96 / 1.12 |
| Gold perp 2025-12 → 2026-11 | video rules, 2R | 79 | 0.69 | 0.65 / 0.91 |

Other variants (Z = 1.0 or 2.0, no bias filter, target = next level): every result stays inside the random range on all three markets.

**ES on TradingView** (`trading-desk/va_trapped_orderflow.pine`):
- Run with Deep Backtesting on CME_MINI:ES1!, 5m, 2024-01 → 2026-12, 09:30–11:30 New York.
- Delta = 1m up/down volume. 1 contract, $2.50 per side + 1 tick of slippage.
- **103 trades, win 42%, PF 1.02, net +$822 over 3 years**, max drawdown $16,015.

## Verdict
**No edge.** The textbook "trapped seller at a value-area level" setup trades like a coin flip on 4 futures markets.
- Whatever the trader gets out of it is discretionary reading that the rules do not capture, or survivorship in the P&L screenshots.
- **Not adopted.** The Pine script stays as a study tool: it draws the prior VAH/POC/VAL, trap dots and L/S marks.
