"""Two order-flow absorption models (Kenneth Baggett clip #2 + 'Key Levels + Absorption is all you need' clip),
tested on BTCUSDT perp 1m klines 2021-2026 with real taker buy/sell volume (delta), aggregated to 5m.
A  KEY LEVEL FADE : a 5m bar trades through the previous UTC day's high (low) with heavy aggressive buying (selling)
                    (>= k x 60-bar median), delta in that direction, but closes back inside the level in its lower (upper) half
                    = absorbed by a passive wall. Next 1-3 bars: no new extreme, a bar with opposite delta and body -> enter at close.
                    Stop beyond the absorption extreme (+0.02%). Target rr x risk.
B  TREND PULLBACK : uptrend (price > 1H EMA50 and EMA50 rising over 5h), pullback (close >= 0.3% below the 5m 24-bar high),
                    absorption bar = heavy aggressive selling, delta<0, close in top half; confirmation as above -> long.
                    Stop below absorption low (+0.02%). Target = the 24-bar swing high ('liquidity'), needs >= 1R.  Short mirror.
Usage: python absorb2.py
"""
import numpy as np, pandas as pd

b = pd.read_pickle("btc_kl_1m.pkl")
m5 = b.resample("5min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "bv": "sum", "sv": "sum"}).dropna()
O, H, L, C, BV, SV = (m5[k].to_numpy() for k in ["o", "h", "l", "c", "bv", "sv"]); D = BV - SV; N = len(m5); T = m5.index
medB = pd.Series(BV).rolling(60).median().to_numpy(); medS = pd.Series(SV).rolling(60).median().to_numpy()
day = pd.Series(T.date, index=T)
dh = m5.h.groupby(T.date).max(); dl = m5.l.groupby(T.date).min()
PDH = day.map(dh.shift(1)).to_numpy(dtype=float); PDL = day.map(dl.shift(1)).to_numpy(dtype=float)
h1 = b.c.resample("1h").last().dropna(); ema = h1.ewm(span=50, adjust=False).mean()
ema_rise = (ema - ema.shift(5)) > 0
known = ema.index + pd.Timedelta("1h")
EMA = pd.Series(ema.to_numpy(), index=known).reindex(T, method="ffill").to_numpy()
UP = pd.Series(ema_rise.to_numpy(), index=known).reindex(T, method="ffill").fillna(False).to_numpy()
EMA_FALL = pd.Series(((ema - ema.shift(5)) < 0).to_numpy(), index=known).reindex(T, method="ffill").fillna(False).to_numpy()
HH24 = pd.Series(H).rolling(24).max().shift(1).to_numpy(); LL24 = pd.Series(L).rolling(24).min().shift(1).to_numpy()


def absorb_long(a, k):  # heavy selling absorbed
    rg = H[a] - L[a]
    return rg > 0 and SV[a] >= k * medS[a] and D[a] < 0 and C[a] >= L[a] + 0.5 * rg


def absorb_short(a, k):
    rg = H[a] - L[a]
    return rg > 0 and BV[a] >= k * medB[a] and D[a] > 0 and C[a] <= H[a] - 0.5 * rg


def run(model="A", k=2.0, rr=2.0, cost=0.0001, rand=False, seed=0, maxhold=72, ny_only=False):
    rng = np.random.default_rng(seed); out = []; busy = -1
    hours = T.tz_convert("America/New_York").hour
    for i in range(80, N - 1):
        if i <= busy: continue
        if ny_only and not (9 <= hours[i] < 12): continue
        sig = 0
        for a in range(i - 3, i):
            if model == "A":
                if (H[a] > PDH[a] and C[a] < PDH[a] and absorb_short(a, k) and H[a + 1:i + 1].max() <= H[a]
                        and D[i] < 0 and C[i] < O[i]): sig, ext, tgt = -1, H[a], None; break
                if (L[a] < PDL[a] and C[a] > PDL[a] and absorb_long(a, k) and L[a + 1:i + 1].min() >= L[a]
                        and D[i] > 0 and C[i] > O[i]): sig, ext, tgt = 1, L[a], None; break
            else:
                if (UP[a] and C[a] > EMA[a] and C[a] <= HH24[a] * (1 - 0.003) and absorb_long(a, k)
                        and L[a + 1:i + 1].min() >= L[a] and D[i] > 0 and C[i] > O[i]): sig, ext, tgt = 1, L[a], HH24[a]; break
                if (EMA_FALL[a] and C[a] < EMA[a] and C[a] >= LL24[a] * (1 + 0.003) and absorb_short(a, k)
                        and H[a + 1:i + 1].max() <= H[a] and D[i] < 0 and C[i] < O[i]): sig, ext, tgt = -1, H[a], LL24[a]; break
        if not sig: continue
        e = C[i]; risk = abs(e - ext) + e * 0.0002
        reward = rr * risk if tgt is None else (tgt - e) * sig
        if reward < risk: continue
        side = rng.choice([-1, 1]) if rand else sig
        r = None
        for j in range(i + 1, min(i + 1 + maxhold, N)):
            if side > 0:
                if L[j] <= e - risk: r = -risk; break
                if H[j] >= e + reward: r = reward; break
            else:
                if H[j] >= e + risk: r = -risk; break
                if L[j] <= e - reward: r = reward; break
        if r is None: r = side * (C[j] - e)
        r -= cost * e
        out.append((T[i], side, risk / e * 100, r / risk)); busy = j
    return pd.DataFrame(out, columns=["t", "side", "risk_pct", "R"])


def st(tr, lab):
    if len(tr) == 0: return dict(label=lab, n=0)
    pf = lambda x: round(x.R[x.R > 0].sum() / max(1e-9, -x.R[x.R < 0].sum()), 2) if len(x) else np.nan
    y = tr.t.dt.year
    return dict(label=lab, n=len(tr), win=round((tr.R > 0).mean() * 100, 1), pf=pf(tr), avgR=round(tr.R.mean(), 3),
                risk_pct=round(tr.risk_pct.median(), 3), dev=pf(tr[y <= 2023]), hold=pf(tr[y >= 2024]))


if __name__ == "__main__":
    rows = []
    for model in ["A", "B"]:
        for kw, lab in [(dict(), "base c=0.01%"), (dict(cost=0.0), "no cost"), (dict(k=3.0), "k=3"),
                        (dict(ny_only=True), "NY 9-12 only")] + ([(dict(rr=1.5), "RR 1.5"), (dict(rr=3.0), "RR 3")] if model == "A" else []):
            rows.append(st(run(model, **kw), f"{model} {lab}"))
        for c in [0.0001, 0.0]:
            pfs = [st(run(model, cost=c, rand=True, seed=s), "")["pf"] for s in range(8)]
            rows.append(dict(label=f"{model} RANDOM c={c*100:.2f}%: mean {np.mean(pfs):.2f} [{min(pfs)}-{max(pfs)}]"))
    print(pd.DataFrame(rows).to_string(index=False))
    for model in ["A", "B"]:
        x = run(model); print(model, x.groupby(x.t.dt.year).apply(lambda g: f"n={len(g)} pf={g.R[g.R>0].sum()/-g.R[g.R<0].sum():.2f}").to_dict())
