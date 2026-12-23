"""Value-area + trapped/absorbed aggressor strategy (DeepCharts/Bookmap video series), on perp futures with real taker delta.
Session = UTC day. Prior-day volume profile from 1m bars (bin = 0.05% of price): POC, VAH, VAL (70%).
Long at level L in {VAH, POC, VAL}:
  trap bar t: touches L (low <= L + tol and close >= L - tol), delta z <= -Z (aggressive sellers) and close >= open
              or close in upper half of bar (sellers did not push the market down)
  push bar e within 3 bars after t: delta z >= +1, close > high[t]  -> buy at close[e]
  stop = lowest low t..e - 0.02%. Target: 2R, or next profile level above (VAH->prior-day high, POC->VAH, VAL->POC).
Short mirror. Bias filter (video): today's open above prior VA -> longs only; below -> shorts only; inside -> both.
Max 2 trades/day. tol = 0.25 x ATR14.
Usage: python vatrap.py DATA.pkl [start_date]
"""
import sys, numpy as np, pandas as pd
b = pd.read_pickle(sys.argv[1])
if len(sys.argv) > 2: b = b[b.index >= sys.argv[2]]
b["v"] = b.bv + b.sv; b["tp"] = (b.h + b.l + b.c) / 3
x = b.resample("5min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "bv": "sum", "sv": "sum"}).dropna()
O, H, L, C = (x[k].to_numpy() for k in "ohlc"); D = (x.bv - x.sv).to_numpy(); T = x.index; N = len(x)
day = T.floor("D")
dz = ((pd.Series(D) - pd.Series(D).rolling(100).mean()) / pd.Series(D).rolling(100).std()).to_numpy()
TR = np.maximum(H - L, np.maximum(abs(H - np.roll(C, 1)), abs(L - np.roll(C, 1)))); ATR = pd.Series(TR).rolling(14).mean().to_numpy()

prof = {}
for d, g in b.groupby(b.index.floor("D")):
    if len(g) < 600: continue
    bs = g.c.iloc[-1] * 0.0005
    k = np.floor(g.tp / bs).astype(int); vol = g.v.groupby(k).sum().sort_index()
    poc = vol.idxmax(); tot = vol.sum(); lo = hi = poc; acc = vol[poc]
    idx = list(vol.index)
    while acc < 0.7 * tot:
        up = vol.get(hi + 1, 0) if hi + 1 <= idx[-1] else -1; dn = vol.get(lo - 1, 0) if lo - 1 >= idx[0] else -1
        if up < 0 and dn < 0: break
        if up >= dn: hi += 1; acc += max(up, 0)
        else: lo -= 1; acc += max(dn, 0)
    prof[d] = dict(poc=(poc + .5) * bs, vah=(hi + 1) * bs, val=lo * bs, ph=g.h.max(), pl=g.l.min())
days = sorted(prof); prev = {days[i]: prof[days[i - 1]] for i in range(1, len(days)) if (days[i] - days[i - 1]).days == 1}


def signals(Z=1.5, use_bias=True):
    out = []; cnt = {}; first = {}
    for i in range(N):
        first.setdefault(day[i], O[i])
    for t in range(100, N - 4):
        d = day[t]; p = prev.get(d)
        if p is None or np.isnan(ATR[t]) or cnt.get(d, 0) >= 2: continue
        op = first[d]; bias = 1 if op > p["vah"] else -1 if op < p["val"] else 0
        tol = 0.25 * ATR[t]; mid = (H[t] + L[t]) / 2
        lv = [("vah", p["vah"], p["ph"]), ("poc", p["poc"], p["vah"]), ("val", p["val"], p["poc"])]
        lvs = [("val", p["val"], p["pl"]), ("poc", p["poc"], p["val"]), ("vah", p["vah"], p["poc"])]
        if (not use_bias or bias >= 0) and dz[t] <= -Z and (C[t] >= O[t] or C[t] >= mid):
            for name, Lv, tgt in lv:
                if L[t] <= Lv + tol and C[t] >= Lv - tol:
                    for e in range(t + 1, min(t + 4, N)):
                        if day[e] != d: break
                        if dz[e] >= 1 and C[e] > H[t]:
                            out.append((e, 1, L[t:e + 1].min(), tgt)); cnt[d] = cnt.get(d, 0) + 1; break
                    break
        if (not use_bias or bias <= 0) and dz[t] >= Z and (C[t] <= O[t] or C[t] <= mid):
            for name, Lv, tgt in lvs:
                if H[t] >= Lv - tol and C[t] <= Lv + tol:
                    for e in range(t + 1, min(t + 4, N)):
                        if day[e] != d: break
                        if dz[e] <= -1 and C[e] < L[t]:
                            out.append((e, -1, H[t:e + 1].max(), tgt)); cnt[d] = cnt.get(d, 0) + 1; break
                    break
    return out


def run(sig, target="2R", cost=0.0002, hold=72, rand=False, seed=0):
    r_ = np.random.default_rng(seed); out = []; busy = -1
    for e, side, ext, tgt in sig:
        if e <= busy: continue
        en = C[e]; risk = abs(en - ext) + en * 0.0002
        sd = r_.choice([-1, 1]) if rand else side
        td = 2 * risk if target == "2R" else max(abs(tgt - en), 0.5 * risk)
        r = None
        for k in range(e + 1, min(e + 1 + hold, N)):
            if sd > 0:
                if L[k] <= en - risk: r = -risk; break
                if H[k] >= en + td: r = td; break
            else:
                if H[k] >= en + risk: r = -risk; break
                if L[k] <= en - td: r = td; break
        if r is None: r = sd * (C[k] - en)
        out.append((T[e], (r - cost * en) / risk)); busy = k
    return pd.DataFrame(out, columns=["t", "R"])


pf = lambda s: round(s[s > 0].sum() / max(1e-9, -s[s < 0].sum()), 2) if len(s) else np.nan
rows = []; mid = T[0] + (T[-1] - T[0]) / 2
for lab, kw in [("video rules Z=1.5 + bias", {}), ("Z=1.0 + bias", dict(Z=1.0)), ("Z=2.0 + bias", dict(Z=2.0)), ("Z=1.5 no bias", dict(use_bias=False))]:
    s = signals(**kw)
    for tg in ("2R", "level"):
        r = run(s, target=tg); rnd = [pf(run(s, target=tg, rand=True, seed=q).R) for q in range(30)]
        rows.append(dict(rule=lab, target=tg, n=len(r), win=round((r.R > 0).mean() * 100, 1), pf=pf(r.R),
                         h1=pf(r.R[r.t < mid]), h2=pf(r.R[r.t >= mid]), rand_mean=round(np.mean(rnd), 2), rand_p95=round(np.percentile(rnd, 95), 2)))
print(sys.argv[1], T[0].date(), "->", T[-1].date()); print(pd.DataFrame(rows).to_string(index=False))
