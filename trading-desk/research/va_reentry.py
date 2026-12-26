"""Value-area re-entry (Fabio Valentini idea, LuxAlgo indicator version) — backtest.

Session = UTC day (crypto trades 24/7). Profile of day D-1 built from 5m bars: volume of each bar spread evenly
over the price rows its range covers, 100 rows per day. POC = biggest row; value area grown from the POC towards the
larger neighbour until it holds VA% of the volume (standard method). Levels of D-1 are traded during day D.

LONG (short is the mirror):
  1. a bar closes below VAL (the break bar, B);
  2. bars after B have falling volume: the last bar before the signal has less volume than B;
  3. within N bars after B, a bullish bar closes back above VAL with more volume than the bar before it
     (variant "engulf": it must also be a bullish engulfing candle);
  4. enter at the signal close, stop = lowest low since B, target = VAH (variant: 2R).
Exit at stop / target / end of the UTC day. Stop first if both are touched in one bar. One position at a time.
Costs per side as a fraction of price. Sizing in R (1% risk), notional capped at 10x equity.
Dev 2023-2024, holdout 2025-2026-12-20.
"""
import glob, sys
import numpy as np, pandas as pd

RAW = sys.argv[1]

def load(sym):
    fs = sorted(glob.glob(f"{RAW}/{sym}-5m-202[3-6]-*.csv"))
    df = pd.concat(pd.read_csv(f, header=None, usecols=[0, 1, 2, 3, 4, 5]) for f in fs)
    df.columns = ["t", "o", "h", "l", "c", "v"]
    t = df["t"].astype("int64")
    df["t"] = pd.to_datetime(np.where(t > 1e14, t // 1000, t), unit="ms", utc=True)
    return df.drop_duplicates("t").set_index("t").sort_index()

def profiles(m5, va_pct, rows=100):
    out = {}
    for day, d in m5.groupby(m5.index.floor("1D")):
        lo, hi = d["l"].min(), d["h"].max()
        if hi <= lo or d["v"].sum() <= 0:
            continue
        edges = np.linspace(lo, hi, rows + 1)
        vol = np.zeros(rows)
        for l, h, v in zip(d["l"].values, d["h"].values, d["v"].values):
            a = min(int((l - lo) / (hi - lo) * rows), rows - 1)
            b = min(int((h - lo) / (hi - lo) * rows), rows - 1)
            vol[a:b + 1] += v / (b - a + 1)
        poc = int(vol.argmax()); i = j = poc; tot = vol[poc]
        while tot < va_pct * vol.sum():
            up = vol[j + 1] if j + 1 < rows else -1
            dn = vol[i - 1] if i - 1 >= 0 else -1
            if up >= dn: j += 1; tot += up
            else: i -= 1; tot += dn
        out[day + pd.Timedelta("1D")] = (edges[i], edges[j + 1], (edges[poc] + edges[poc + 1]) / 2)  # used next day
    return out

def resample(df, rule):
    return df.resample(rule, label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()

def run(bars, prof, N=5, engulf=False, target="vah", cost=0.0005):
    o, h, l, c, v = (bars[k].values for k in "ohlcv")
    days = bars.index.floor("1D")
    trades = []
    pos = None
    brk = {1: None, -1: None}   # break bar index for long (1) / short (-1) setups
    for i in range(1, len(bars)):
        d = days[i]
        if d not in prof:
            continue
        val, vah, poc = prof[d]
        if days[i - 1] != d:
            brk = {1: None, -1: None}
        if pos:  # manage open trade
            side, entry, stop, tgt, t0 = pos
            hit_s = l[i] <= stop if side == 1 else h[i] >= stop
            hit_t = h[i] >= tgt if side == 1 else l[i] <= tgt
            last = i + 1 == len(bars) or days[i + 1] != d
            if hit_s or hit_t or last:
                ex = stop if hit_s else (tgt if hit_t else c[i])
                ret = side * (ex - entry) / entry - 2 * cost
                trades.append((bars.index[t0], side, abs(entry - stop) / entry, ret))
                pos = None
            continue
        for side in (1, -1):
            outside = c[i] < val if side == 1 else c[i] > vah
            b = brk[side]
            if b is None:
                if outside:
                    brk[side] = i
                continue
            if i - b > N:
                brk[side] = i if outside else None
                continue
            back_in = c[i] > val if side == 1 else c[i] < vah
            candle = c[i] > o[i] if side == 1 else c[i] < o[i]
            vol_up = v[i] > v[i - 1]
            vol_fading = (i - 1 == b) or (v[i - 1] < v[b])
            eng = (not engulf) or ((c[i] > o[i - 1] and o[i] <= c[i - 1]) if side == 1 else (c[i] < o[i - 1] and o[i] >= c[i - 1]))
            if back_in and candle and vol_up and vol_fading and eng:
                ext = l[b:i + 1].min() if side == 1 else h[b:i + 1].max()
                entry = c[i]; risk = abs(entry - ext)
                if risk <= 0:
                    brk[side] = None; continue
                tgt = (vah if side == 1 else val) if target == "vah" else entry + side * 2 * risk
                if (tgt - entry) * side <= 0:
                    brk[side] = None; continue
                pos = (side, entry, ext, tgt, i)
                brk = {1: None, -1: None}
                break
    return pd.DataFrame(trades, columns=["t", "side", "risk", "ret"])

def stats(tr):
    if tr.empty:
        return dict(n=0)
    R = tr["ret"] / tr["risk"]
    g, lo = tr["ret"][tr["ret"] > 0].sum(), -tr["ret"][tr["ret"] <= 0].sum()
    eq = peak = 1.0; mdd = 0.0
    for r, rk in zip(tr["ret"], tr["risk"]):
        eq *= 1 + min(0.01 / rk, 10.0) * r; peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak)
    return dict(n=len(tr), win=round((tr["ret"] > 0).mean() * 100), pf=round(g / lo, 2) if lo else 99,
                avgR=round(R.mean(), 2), stop=round(tr["risk"].median() * 100, 2), ret=round((eq - 1) * 100), mdd=round(mdd * 100))

rows = []
for sym, name in [("BTCUSDT", "Bitcoin"), ("PAXGUSDT", "Gold (PAXG, thin volume)")]:
    m5 = load(sym)
    for va in [0.70, 0.50]:
        prof = profiles(m5, va)
        for tf in ["5min", "15min", "30min"]:
            bars = m5 if tf == "5min" else resample(m5, tf)
            for engulf in [False, True]:
                for target in ["vah", "2R"]:
                    for cost in [0.0, 0.0005]:
                        tr = run(bars, prof, engulf=engulf, target=target, cost=cost)
                        dev, hold = tr[tr["t"] < "2025-01-01"], tr[tr["t"] >= "2025-01-01"]
                        s, sd, sh = stats(tr), stats(dev), stats(hold)
                        rows.append(dict(asset=name, va=f"{int(va*100)}%", tf=tf, engulf=engulf, target=target,
                                         cost=f"{cost*100:.2f}%", n=s.get("n"), win=s.get("win"), pf=s.get("pf"),
                                         avgR=s.get("avgR"), stop=s.get("stop"), dev_pf=sd.get("pf"),
                                         hold_pf=sh.get("pf"), ret=s.get("ret"), mdd=s.get("mdd")))
out = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
print(out.to_string(index=False))
out.to_csv("va_reentry.csv", index=False)
