"""'Order Flow VWAP Deviation' (LuxAlgo Quant build, video): NQ 5m idea, tested on perp futures with real delta.
Long (mirror for short), session = UTC day:
 1. extension: bar low <= session VWAP - 2 sd
 2. stop run: the low sweeps the latest unswept session pivot low (5 bars each side, confirmed)
 3. volume at level: session volume-profile bin (from 1m bars, rows = 30 over session range so far) holding the
    sweep low has volume >= K x average bin volume (video shows 1.6x-5x), and buyers > sellers in that bin (B)
 4. trigger: bullish engulfing 5m bar within 3 bars after the sweep -> enter at its close
Stop: sweep low - 0.01%. Targets: session VWAP (video) or 2R. Max hold 48 bars.
Usage: python vwapsweep.py DATA.pkl
"""
import sys, numpy as np, pandas as pd
b = pd.read_pickle(sys.argv[1])
b["d"] = b.bv - b.sv; b["v"] = b.bv + b.sv; b["tp"] = (b.h + b.l + b.c) / 3
x = b.resample("5min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "bv": "sum", "sv": "sum"}).dropna()
O, H, L, C = (x[k].to_numpy() for k in "ohlc"); V = (x.bv + x.sv).to_numpy(); T = x.index; N = len(x)
day = T.floor("D").values; tp = (H + L + C) / 3
g = pd.DataFrame({"pv": tp * V, "v": V, "p2": tp * tp * V, "d": day})
cv = g.groupby("d").v.cumsum().to_numpy() + 1e-12
VW = g.groupby("d").pv.cumsum().to_numpy() / cv
SD = np.sqrt(np.maximum(g.groupby("d").p2.cumsum().to_numpy() / cv - VW ** 2, 0))
m_tp, m_v, m_d, m_t = b.tp.to_numpy(), b.v.to_numpy(), b.d.to_numpy(), b.index.values
day_start = {}
for i in range(N):
    day_start.setdefault(day[i], i)


def bin_stats(i, price):
    """volume multiple and delta of the session profile bin containing price, using 1m bars up to end of 5m bar i"""
    s = np.searchsorted(m_t, T[day_start[day[i]]].to_datetime64()); e = np.searchsorted(m_t, (T[i] + pd.Timedelta("5min")).to_datetime64())
    p, v, d = m_tp[s:e], m_v[s:e], m_d[s:e]
    lo, hi = p.min(), p.max()
    if hi <= lo: return 0, 0
    rows = 30; bs = (hi - lo) / rows
    idx = np.clip(((p - lo) / bs).astype(int), 0, rows - 1)
    bv = np.bincount(idx, v, rows); bd = np.bincount(idx, d, rows)
    k = int(np.clip((price - lo) / bs, 0, rows - 1))
    avg = bv[bv > 0].mean()
    return bv[k] / avg, bd[k]


def signals(K=1.6, need_side=True, need_eng=True, need_band=True):
    out = []; n = 5; ph = pl = None  # latest unswept pivots (price)
    sweepL = sweepH = None  # (bar, extreme)
    for i in range(2 * n + 1, N):
        if day[i] != day[i - 1]: ph = pl = sweepL = sweepH = None
        j = i - n
        if day[j] == day[i] and j - n >= day_start[day[i]]:
            if H[j] == H[j - n:j + n + 1].max(): ph = H[j]
            if L[j] == L[j - n:j + n + 1].min(): pl = L[j]
        if pl is not None and L[i] < pl:
            if (not need_band or L[i] <= VW[i] - 2 * SD[i]):
                mult, dd = bin_stats(i, L[i])
                if mult >= K and (not need_side or dd > 0): sweepL = (i, L[i])
            pl = None
        if ph is not None and H[i] > ph:
            if (not need_band or H[i] >= VW[i] + 2 * SD[i]):
                mult, dd = bin_stats(i, H[i])
                if mult >= K and (not need_side or dd < 0): sweepH = (i, H[i])
            ph = None
        if sweepL and i - sweepL[0] <= 3:
            ext = min(sweepL[1], L[sweepL[0]:i + 1].min())
            eng = C[i] > O[i] and O[i - 1] > C[i - 1] and C[i] >= O[i - 1] and O[i] <= C[i - 1]
            if (eng if need_eng else C[i] > O[i]) and C[i] < VW[i]:
                out.append((i, 1, ext)); sweepL = None
        if sweepH and i - sweepH[0] <= 3:
            ext = max(sweepH[1], H[sweepH[0]:i + 1].max())
            eng = C[i] < O[i] and O[i - 1] < C[i - 1] and C[i] <= O[i - 1] and O[i] >= C[i - 1]
            if (eng if need_eng else C[i] < O[i]) and C[i] > VW[i]:
                out.append((i, -1, ext)); sweepH = None
    return out


def run(sig, target="vwap", rr=2.0, cost=0.00005, hold=48, rand=False, seed=0):
    r_ = np.random.default_rng(seed); out = []; busy = -1
    for i, side, ext in sig:
        if i <= busy or i >= N - 2: continue
        e = C[i]; risk = abs(e - ext) + e * 0.0001
        sd = r_.choice([-1, 1]) if rand else side
        tgt_dist = abs(VW[i] - e) if (target == "vwap" and not rand) else rr * risk
        if target == "vwap" and rand: tgt_dist = abs(VW[i] - e)
        r = None
        for k in range(i + 1, min(i + 1 + hold, N)):
            if sd > 0:
                if L[k] <= e - risk: r = -risk; break
                if H[k] >= e + tgt_dist: r = tgt_dist; break
            else:
                if H[k] >= e + risk: r = -risk; break
                if L[k] <= e - tgt_dist: r = tgt_dist; break
        if r is None: r = sd * (C[k] - e)
        out.append((T[i], (r - cost * e) / risk)); busy = k
    return pd.DataFrame(out, columns=["t", "R"])


pf = lambda s: round(s[s > 0].sum() / max(1e-9, -s[s < 0].sum()), 2) if len(s) else np.nan
if __name__ == "__main__":
    rows = []
    mid = T[0] + (T[-1] - T[0]) / 2
    for lab, kw in [("video rules K=1.6", {}), ("K=2.5", dict(K=2.5)), ("no B/S filter", dict(need_side=False)),
                    ("any reversal bar", dict(need_eng=False)), ("no 2sd band", dict(need_band=False))]:
        s = signals(**kw)
        for tg in ("vwap", "2R"):
            r = run(s, target=tg)
            rnd = [pf(run(s, target=tg, rand=True, seed=q).R) for q in range(30)]
            rows.append(dict(rule=lab, target=tg, n=len(r), win=round((r.R > 0).mean() * 100, 1) if len(r) else 0,
                             pf=pf(r.R), avgR=round(r.R.mean(), 2) if len(r) else 0,
                             first_half=pf(r.R[r.t < mid]), second_half=pf(r.R[r.t >= mid]),
                             rand_mean=round(np.nanmean(rnd), 2), rand_p95=round(np.nanpercentile(rnd, 95), 2)))
    print(sys.argv[1], T[0].date(), "->", T[-1].date()); print(pd.DataFrame(rows).to_string(index=False))
