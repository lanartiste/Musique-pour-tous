"""Order-flow playbook on gold perpetual futures (Binance XAUUSDT, real taker delta), 2025-12-11 -> 2026-11-30.
Session = UTC day (CVD and VWAP reset). Dev = before 2026-06-01, holdout = after.
Every signal is known at the close of bar i; entry at that close. Stop beyond the signal extreme (min 0.5 ATR14).
  OF1 CVD divergence     : higher swing high (3-bar fractal, same session, <=60 bars apart) with lower CVD -> short; mirror
  OF2 absorption         : bar at 20-bar high, volume z>2, delta z>1.5 (aggressive buyers) yet close in lower half -> short; mirror
  OF3 exhaustion         : close > VWAP+2sd and delta z>2.5, next bar fails to make a new high -> short at its close; mirror
  OF4 initiative break   : close breaks 60-bar range with delta z>2 and close in top 25% of bar -> follow (long); mirror
  OF5 VWAP delta pullback: session above VWAP for 30 bars, bar touches VWAP, closes green with delta z>1.5 -> long; mirror
  OF6 trapped traders    : breakout bar above 20-bar high with delta z>2; within 3 bars a close back below the old high -> short; mirror
Usage: python goldof.py DATA.pkl 1min|5min
"""
import sys, numpy as np, pandas as pd

DATA, TF = sys.argv[1], sys.argv[2]
b = pd.read_pickle(DATA)
x = b.resample(TF).agg({"o": "first", "h": "max", "l": "min", "c": "last", "bv": "sum", "sv": "sum"}).dropna()
O, H, L, C = (x[k].to_numpy() for k in "ohlc"); D = (x.bv - x.sv).to_numpy(); V = (x.bv + x.sv).to_numpy()
T = x.index; N = len(x); day = T.floor("D").values
CVD = pd.Series(D).groupby(day).cumsum().to_numpy()
tp = (H + L + C) / 3
g = pd.DataFrame({"pv": tp * V, "v": V, "p2": tp * tp * V, "d": day})
cv = g.groupby("d").v.cumsum().to_numpy() + 1e-12
VW = g.groupby("d").pv.cumsum().to_numpy() / cv
SD = np.sqrt(np.maximum(g.groupby("d").p2.cumsum().to_numpy() / cv - VW ** 2, 0))
z = lambda a, w=100: ((pd.Series(a) - pd.Series(a).rolling(w).mean()) / pd.Series(a).rolling(w).std()).to_numpy()
dz, vz = z(D), z(V)
TR = np.maximum(H - L, np.maximum(abs(H - np.roll(C, 1)), abs(L - np.roll(C, 1))))
ATR = pd.Series(TR).rolling(14).mean().to_numpy()
HH20 = pd.Series(H).rolling(20).max().shift(1).to_numpy(); LL20 = pd.Series(L).rolling(20).min().shift(1).to_numpy()
HH60 = pd.Series(H).rolling(60).max().shift(1).to_numpy(); LL60 = pd.Series(L).rolling(60).min().shift(1).to_numpy()
abv = pd.Series(C > VW).groupby(day).transform(lambda s: s.rolling(30).sum()).to_numpy()
rng = np.maximum(H - L, 1e-9); pos = (C - L) / rng


def signals(m):
    out = []
    if m == "OF1":
        n = 3; lh = ll = None
        for i in range(2 * n + 1, N):
            j = i - n
            if H[j] == H[j - n:j + n + 1].max():
                if lh and j - lh[0] <= 60 and day[j] == day[lh[0]] and H[j] > lh[1] and CVD[j] < lh[2]: out.append((i, -1, H[j]))
                lh = (j, H[j], CVD[j])
            if L[j] == L[j - n:j + n + 1].min():
                if ll and j - ll[0] <= 60 and day[j] == day[ll[0]] and L[j] < ll[1] and CVD[j] > ll[2]: out.append((i, 1, L[j]))
                ll = (j, L[j], CVD[j])
        return out
    for i in range(101, N - 1):
        if m == "OF2":
            if H[i] >= HH20[i] and vz[i] > 2 and dz[i] > 1.5 and pos[i] < 0.5: out.append((i, -1, H[i]))
            elif L[i] <= LL20[i] and vz[i] > 2 and dz[i] < -1.5 and pos[i] > 0.5: out.append((i, 1, L[i]))
        elif m == "OF3":
            k = i - 1
            if C[k] > VW[k] + 2 * SD[k] and dz[k] > 2.5 and H[i] <= H[k]: out.append((i, -1, H[k]))
            elif C[k] < VW[k] - 2 * SD[k] and dz[k] < -2.5 and L[i] >= L[k]: out.append((i, 1, L[k]))
        elif m == "OF4":
            if C[i] > HH60[i] and dz[i] > 2 and pos[i] > 0.75: out.append((i, 1, L[i]))
            elif C[i] < LL60[i] and dz[i] < -2 and pos[i] < 0.25: out.append((i, -1, H[i]))
        elif m == "OF5":
            if abv[i] >= 30 and L[i] <= VW[i] and C[i] > VW[i] and C[i] > O[i] and dz[i] > 1.5: out.append((i, 1, L[i]))
            elif abv[i] == 0 and H[i] >= VW[i] and C[i] < VW[i] and C[i] < O[i] and dz[i] < -1.5: out.append((i, -1, H[i]))
        elif m == "OF6":
            for k in (i - 1, i - 2, i - 3):
                if H[k] > HH20[k] and dz[k] > 2 and C[i] < HH20[k] and all(C[k:i] >= HH20[k]):
                    out.append((i, -1, H[k:i + 1].max())); break
                if L[k] < LL20[k] and dz[k] < -2 and C[i] > LL20[k] and all(C[k:i] <= LL20[k]):
                    out.append((i, 1, L[k:i + 1].min())); break
    return out


SIG = {}


def run(m, rr=2.0, cost=0.00005, hold=60, rand=False, seed=0):
    if m not in SIG: SIG[m] = signals(m)
    r_ = np.random.default_rng(seed); out = []; busy = -1
    for i, side, ext in SIG[m]:
        if i <= busy or i >= N - 2 or np.isnan(ATR[i]): continue
        e = C[i]; risk = max(abs(e - ext) + e * 0.0001, 0.5 * ATR[i])
        sd = r_.choice([-1, 1]) if rand else side
        r = None
        for k in range(i + 1, min(i + 1 + hold, N)):
            if sd > 0:
                if L[k] <= e - risk: r = -risk; break
                if H[k] >= e + rr * risk: r = rr * risk; break
            else:
                if H[k] >= e + risk: r = -risk; break
                if L[k] <= e - rr * risk: r = rr * risk; break
        if r is None: r = sd * (C[k] - e)
        out.append((T[i], risk / e * 100, (r - cost * e) / risk)); busy = k
    return pd.DataFrame(out, columns=["t", "risk_pct", "R"])


pf = lambda s: round(s[s > 0].sum() / max(1e-9, -s[s < 0].sum()), 2) if len(s) else np.nan


def st(tr, lab):
    if not len(tr): return dict(label=lab, n=0)
    dv = tr.t < pd.Timestamp("2026-06-01", tz="UTC")
    return dict(label=lab, n=len(tr), win=round((tr.R > 0).mean() * 100, 1), pf=pf(tr.R), avgR=round(tr.R.mean(), 3),
                risk_pct=round(tr.risk_pct.median(), 3), dev=pf(tr.R[dv]), hold=pf(tr.R[~dv]))


if __name__ == "__main__":
    rows = []
    for m in ["OF1", "OF2", "OF3", "OF4", "OF5", "OF6"]:
        rows.append(st(run(m, cost=0), f"{m} 2R no cost"))
        rows.append(st(run(m), f"{m} 2R CME-like .005%"))
        rows.append(st(run(m, rr=1.0), f"{m} 1R CME-like"))
        rows.append(st(run(m, cost=0.0004), f"{m} 2R Binance .04%"))
        p = [pf(run(m, cost=0, rand=True, seed=s).R) for s in range(20)]
        rows.append(dict(label=f"{m} RANDOM20 no cost: mean {np.mean(p):.2f} p95 {np.percentile(p, 95):.2f}"))
    print(DATA, TF, N, "bars"); print(pd.DataFrame(rows).to_string(index=False))
