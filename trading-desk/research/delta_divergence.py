"""Delta / CVD divergence family on BTCUSDT perpetual futures (Binance), 2021-01 -> 2026-11, real taker delta.
CVD resets every UTC day. Swings = fractals (n bars each side), confirmed n bars later (no look-ahead).
Entries at the close of the confirmation bar. Stop beyond the swing extreme + 0.05%. Target rr x risk. Max hold H bars.
  M1 classic   : new swing high > previous swing high (within 60 bars) while CVD at it < CVD at previous -> short (mirror long)
  M2 classic+loc: M1 and the swing high is above previous-day high or VWAP + 2 sd (session VWAP, UTC day)
  M3 hidden    : uptrend (close > EMA200 of bars and EMA rising): swing low > previous swing low while CVD lower -> long (mirror)
  M4 bar-vs-delta: bar makes 20-bar high, closes green, but its delta z-score (vs 100 bars) < -2 -> short next (mirror)
  M5 confirm   : new swing high > previous AND CVD higher -> long (momentum control; mirror)
Usage: python deltadiv.py 5min|15min
"""
import sys, numpy as np, pandas as pd

TF = sys.argv[1] if len(sys.argv) > 1 else "5min"
b = pd.read_pickle("btc_kl_1m.pkl")
x = b.resample(TF).agg({"o": "first", "h": "max", "l": "min", "c": "last", "bv": "sum", "sv": "sum"}).dropna()
O, H, L, C = (x[k].to_numpy() for k in "ohlc"); D = (x.bv - x.sv).to_numpy(); V = (x.bv + x.sv).to_numpy()
T = x.index; N = len(x); day = T.floor("D")
CVD = pd.Series(D).groupby(day.values).cumsum().to_numpy()
tp = (H + L + C) / 3
g = pd.DataFrame({"pv": tp * V, "v": V, "p2v": tp * tp * V, "d": day.values})
cpv = g.groupby("d").pv.cumsum(); cv = g.groupby("d").v.cumsum(); cp2 = g.groupby("d").p2v.cumsum()
VW = (cpv / cv).to_numpy(); SD = np.sqrt(np.maximum((cp2 / cv).to_numpy() - VW ** 2, 0))
dH = pd.Series(H, index=T).groupby(day).max(); dL = pd.Series(L, index=T).groupby(day).min()
PDH = pd.Series(day).map(dH.shift(1)).to_numpy(dtype=float); PDL = pd.Series(day).map(dL.shift(1)).to_numpy(dtype=float)
EMA = pd.Series(C).ewm(span=200, adjust=False).mean().to_numpy(); EMAup = EMA > np.roll(EMA, 20)
dz = ((pd.Series(D) - pd.Series(D).rolling(100).mean()) / pd.Series(D).rolling(100).std()).to_numpy()
HH20 = pd.Series(H).rolling(20).max().to_numpy(); LL20 = pd.Series(L).rolling(20).min().to_numpy()
n = 3


def signals(model):
    """returns list of (i_entry, side, extreme)"""
    out = []; lastH = lastL = None  # (index, price, cvd)
    for i in range(2 * n + 1, N):
        j = i - n  # candidate swing bar, confirmed at i
        if model == "M4":
            if H[i] >= HH20[i] and C[i] > O[i] and dz[i] < -2: out.append((i, -1, H[i]))
            elif L[i] <= LL20[i] and C[i] < O[i] and dz[i] > 2: out.append((i, 1, L[i]))
            continue
        isH = H[j] == H[j - n:j + n + 1].max(); isL = L[j] == L[j - n:j + n + 1].min()
        if isH:
            if lastH and j - lastH[0] <= 60 and day[j] == day[lastH[0]] and H[j] > lastH[1]:
                lower = CVD[j] < lastH[2]
                if model in ("M1", "M2") and lower:
                    if model == "M1" or H[j] > PDH[j] or H[j] > VW[j] + 2 * SD[j]: out.append((i, -1, H[j]))
                if model == "M5" and not lower: out.append((i, 1, L[j:i + 1].min()))
            if model == "M3" and lastH and j - lastH[0] <= 60 and day[j] == day[lastH[0]] and H[j] < lastH[1] \
                    and CVD[j] > lastH[2] and C[i] < EMA[i] and not EMAup[i]:
                out.append((i, -1, H[j]))
            lastH = (j, H[j], CVD[j])
        if isL:
            if lastL and j - lastL[0] <= 60 and day[j] == day[lastL[0]] and L[j] < lastL[1]:
                higher = CVD[j] > lastL[2]
                if model in ("M1", "M2") and higher:
                    if model == "M1" or L[j] < PDL[j] or L[j] < VW[j] - 2 * SD[j]: out.append((i, 1, L[j]))
                if model == "M5" and not higher: out.append((i, -1, H[j:i + 1].max()))
            if model == "M3" and lastL and j - lastL[0] <= 60 and day[j] == day[lastL[0]] and L[j] > lastL[1] \
                    and CVD[j] < lastL[2] and C[i] > EMA[i] and EMAup[i]:
                out.append((i, 1, L[j]))
            lastL = (j, L[j], CVD[j])
    return out


SIG = {}


def run(model, rr=2.0, cost=0.0002, hold=48, rand=False, seed=0):
    if model not in SIG: SIG[model] = signals(model)
    rng = np.random.default_rng(seed); out = []; busy = -1
    for i, side, ext in SIG[model]:
        if i <= busy or i >= N - 1: continue
        e = C[i]; risk = abs(e - ext) + e * 0.0005
        if risk / e > 0.03: continue
        sd = rng.choice([-1, 1]) if rand else side
        r = None
        for k in range(i + 1, min(i + 1 + hold, N)):
            if sd > 0:
                if L[k] <= e - risk: r = -risk; break
                if H[k] >= e + rr * risk: r = rr * risk; break
            else:
                if H[k] >= e + risk: r = -risk; break
                if L[k] <= e - rr * risk: r = rr * risk; break
        if r is None: r = sd * (C[k] - e)
        r -= cost * e
        out.append((T[i], sd, risk / e * 100, r / risk)); busy = k
    return pd.DataFrame(out, columns=["t", "side", "risk_pct", "R"])


def st(tr, lab):
    if len(tr) == 0: return dict(label=lab, n=0)
    pf = lambda z: round(z[z > 0].sum() / max(1e-9, -z[z < 0].sum()), 2) if len(z) else np.nan
    y = tr.t.dt.year
    return dict(label=lab, n=len(tr), win=round((tr.R > 0).mean() * 100, 1), pf=pf(tr.R), avgR=round(tr.R.mean(), 3),
                risk=round(tr.risk_pct.median(), 3), dev=pf(tr.R[y <= 2023]), hold=pf(tr.R[y >= 2024]))


if __name__ == "__main__":
    rows = []
    for mdl in ["M1", "M2", "M3", "M4", "M5"]:
        for kw, lab in [(dict(), "2R c=.02%"), (dict(cost=0.0), "2R no cost"), (dict(rr=1.0), "1R c=.02%"), (dict(cost=0.0006), "2R c=.06%")]:
            rows.append(st(run(mdl, **kw), f"{mdl} {lab}"))
        pfs = [st(run(mdl, rand=True, seed=s), "")["pf"] for s in range(10)]
        rows.append(dict(label=f"{mdl} RANDOM 2R c=.02%: mean {np.mean(pfs):.2f} [{min(pfs)}-{max(pfs)}]"))
    print(TF); print(pd.DataFrame(rows).to_string(index=False))
