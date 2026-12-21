"""Which timeframe for the Turtle breakout on gold and Bitcoin?

Same rules on every timeframe, counted in that timeframe's bars:
  entry = buy stop at the 20-bar high, fixed stop = entry - 2 x ATR(20), trail = 10-bar low, exit at the first hit.
Long only, one position, conservative fills (gap -> open, entry and stop in one bar -> stopped).
Nothing is tuned except the timeframe itself. Judged out of sample:
  development 2021-01-01 .. 2024-12-31, holdout 2025-01-01 .. 2026-12-20.
Costs per side: 0.02% (cheap) and 0.05% (normal retail incl. spread/slippage).
Sizing: 1% of equity at risk, notional capped at 10x equity.
"""
import glob, sys
import numpy as np, pandas as pd

def load(pattern):
    df = pd.concat(pd.read_csv(f, header=None, usecols=[0, 1, 2, 3, 4]) for f in sorted(glob.glob(pattern)))
    df.columns = ["t", "o", "h", "l", "c"]
    t = df["t"].astype("int64")
    df["t"] = pd.to_datetime(np.where(t > 1e14, t // 1000, t), unit="ms", utc=True)
    return df.drop_duplicates("t").set_index("t").sort_index()

def resample(df, rule):
    return df.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()

def atr(b, n=20):
    pc = b["c"].shift(1)
    tr = pd.concat([b["h"] - b["l"], (b["h"] - pc).abs(), (b["l"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()

def run(b, cost):
    hh = b["h"].rolling(20).max().shift(1).values
    ll = b["l"].rolling(10).min().shift(1).values
    a = atr(b).shift(1).values
    o, h, l, idx = b["o"].values, b["h"].values, b["l"].values, b.index
    out, inpos = [], False
    for i in range(len(b)):
        if np.isnan(hh[i]) or np.isnan(a[i]) or np.isnan(ll[i]):
            continue
        if not inpos and h[i] >= hh[i]:
            entry = max(o[i], hh[i]); fixed = entry - 2 * a[i]; inpos, t_in = True, i
        if inpos:
            stop = fixed if i == t_in else max(fixed, ll[i])
            if l[i] <= stop:
                ex = stop if i == t_in else min(o[i], stop)
                out.append((idx[t_in], (entry - fixed) / entry, (ex - entry) / entry - 2 * cost))
                inpos = False
    return pd.DataFrame(out, columns=["t", "risk", "ret"])

def stats(tr):
    if len(tr) < 1:
        return dict(n=0)
    R = tr["ret"] / tr["risk"]
    g, lo = tr["ret"][tr["ret"] > 0].sum(), -tr["ret"][tr["ret"] <= 0].sum()
    eq = peak = 1.0; mdd = 0.0
    for r, rk in zip(tr["ret"], tr["risk"]):
        eq *= 1 + min(0.01 / rk, 10.0) * r
        peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak)
    return dict(n=len(tr), win=round((tr["ret"] > 0).mean() * 100), pf=round(g / lo, 2) if lo else 99,
                avgR=round(R.mean(), 2), ret=round((eq - 1) * 100), mdd=round(mdd * 100))

def yearly(tr):
    y = tr.groupby(tr["t"].dt.year).apply(lambda d: (d["ret"] / d["risk"]).sum(), include_groups=False)
    return f"{(y > 0).sum()}/{len(y)}"

raw1h, raw5m = sys.argv[1], sys.argv[2]
rows = []
for sym, name in [("PAXGUSDT", "Gold"), ("BTCUSDT", "Bitcoin")]:
    h1 = load(f"{raw1h}/{sym}-1h-*.csv")
    frames = {tf: (h1 if tf == "1h" else resample(h1, tf)) for tf in ["1h", "2h", "4h", "8h", "12h", "1D"]}
    for tf, b in frames.items():
        for cost in [0.0002, 0.0005]:
            tr = run(b, cost)
            tr = tr[tr["t"] >= "2021-01-01"]
            dev, hold = tr[tr["t"] < "2025-01-01"], tr[tr["t"] >= "2025-01-01"]
            sd, sh, sa = stats(dev), stats(hold), stats(tr)
            rows.append(dict(asset=name, tf=tf, cost=f"{cost*100:.2f}%",
                             dev_n=sd["n"], dev_pf=sd.get("pf"), dev_R=sd.get("avgR"),
                             hold_n=sh["n"], hold_pf=sh.get("pf"), hold_R=sh.get("avgR"),
                             all_win=sa.get("win"), all_pf=sa.get("pf"), all_R=sa.get("avgR"),
                             ret_2021_26=sa.get("ret"), mdd=sa.get("mdd"), yrs_up=yearly(tr)))
    m5 = load(f"{raw5m}/{sym}-5m-2026-*.csv")
    for tf in ["5min", "15min", "30min"]:
        b = m5 if tf == "5min" else resample(m5, tf)
        for cost in [0.0002, 0.0005]:
            tr = run(b, cost); s = stats(tr)
            rows.append(dict(asset=name, tf=tf + " (2026 only)", cost=f"{cost*100:.2f}%",
                             hold_n=s["n"], hold_pf=s.get("pf"), hold_R=s.get("avgR"),
                             all_win=s.get("win"), all_pf=s.get("pf"), all_R=s.get("avgR"),
                             ret_2021_26=s.get("ret"), mdd=s.get("mdd")))
out = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(out.to_string(index=False))
out.to_csv("tf_study.csv", index=False)
