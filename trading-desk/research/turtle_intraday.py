"""Turtle breakout backtest on intraday bars (2026), two interpretations.

V1 "daily levels": the video's rules. 20-day high entry, 10-day low trail, 2x ATR(20, daily) fixed stop.
   Levels come from completed UTC days only; execution happens on the 5m/15m bars (exact intraday fills).
V2 "bar levels": the same rules counted in bars of the chart (20-bar high, 10-bar low, ATR(20) of the bars).

Long only, one position at a time, stop-order entry, stops checked every bar.
Conservative fills: gap through a level fills at the open; entry and stop in the same bar = stopped out.
Cost = per side, as a fraction of price (commission + spread + slippage).
Sizing: 1% of equity at risk per trade, notional capped at 10x equity (paper crypto leverage).
"""
import glob, sys
import numpy as np, pandas as pd

RAW = sys.argv[1]

def load(sym):
    fs = sorted(glob.glob(f"{RAW}/{sym}-5m-2026-*.csv"))
    df = pd.concat(pd.read_csv(f, header=None, usecols=[0, 1, 2, 3, 4]) for f in fs)
    df.columns = ["t", "o", "h", "l", "c"]
    df["t"] = pd.to_datetime(df["t"], unit="us", utc=True)
    return df.drop_duplicates("t").set_index("t").sort_index()

def resample(df, rule):
    return df.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()

def atr(h, l, c, n=20):
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()

def levels(bars, mode):
    if mode == "bar":
        hh = bars["h"].rolling(20).max().shift(1)
        ll = bars["l"].rolling(10).min().shift(1)
        a = atr(bars["h"], bars["l"], bars["c"]).shift(1)
        return hh.values, ll.values, a.values
    d = resample(bars, "1D")
    dh = d["h"].rolling(20).max().shift(1)   # known at the start of each day
    dl = d["l"].rolling(10).min().shift(1)
    da = atr(d["h"], d["l"], d["c"]).shift(1)
    day = bars.index.floor("1D")
    return dh.reindex(day).values, dl.reindex(day).values, da.reindex(day).values

def run(bars, mode, cost):
    hh, ll, a = levels(bars, mode)
    o, h, l = bars["o"].values, bars["h"].values, bars["l"].values
    trades, inpos = [], False
    for i in range(len(bars)):
        if np.isnan(hh[i]) or np.isnan(a[i]):
            continue
        if not inpos and h[i] >= hh[i]:
            entry = max(o[i], hh[i])
            fixed = entry - 2 * a[i]
            inpos, t_in = True, i
        if inpos:
            stop = max(fixed, ll[i]) if not np.isnan(ll[i]) else fixed
            if stop >= entry and i == t_in:
                stop = fixed  # trail above a fresh entry can't apply on the entry bar
            if l[i] <= stop:
                ex = min(o[i], stop) if i > t_in else stop
                risk_pct = (entry - fixed) / entry
                ret = (ex - entry) / entry - 2 * cost
                trades.append((bars.index[t_in], bars.index[i], entry, ex, risk_pct, ret))
                inpos = False
    return pd.DataFrame(trades, columns=["t_in", "t_out", "entry", "exit", "risk_pct", "ret"])

def stats(tr):
    if tr.empty:
        return dict(trades=0)
    R = tr["ret"] / tr["risk_pct"]
    wins, losses = tr["ret"][tr["ret"] > 0].sum(), -tr["ret"][tr["ret"] <= 0].sum()
    eq, peak, mdd = 1.0, 1.0, 0.0
    for r, rp in zip(tr["ret"], tr["risk_pct"]):
        lev = min(0.01 / rp, 10.0)
        eq *= 1 + lev * r
        peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak)
    return dict(trades=len(tr), win=round((tr["ret"] > 0).mean() * 100, 1),
                pf=round(wins / losses, 2) if losses > 0 else float("inf"),
                avgR=round(R.mean(), 3), totalR=round(R.sum(), 1),
                stop_med=round(tr["risk_pct"].median() * 100, 2),
                ret=round((eq - 1) * 100, 1), mdd=round(mdd * 100, 1))

rows = []
for sym, name in [("PAXGUSDT", "Gold (PAXG)"), ("BTCUSDT", "Bitcoin")]:
    m5 = load(sym)
    bh = (m5["c"].iloc[-1] / m5["o"].iloc[0] - 1) * 100
    for tf in ["5min", "15min"]:
        bars = m5 if tf == "5min" else resample(m5, tf)
        for mode in ["daily", "bar"]:
            for cost in [0.0, 0.0002, 0.0005]:
                s = stats(run(bars, mode, cost))
                rows.append(dict(asset=name, tf=tf, levels=mode, cost_pct=cost * 100, bh=round(bh, 1), **s))
out = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(out.to_string(index=False))
out.to_csv("results.csv", index=False)
