"""Candice (Chart Fanatics) ICT scalping model: liquidity sweep + inverted FVG (IFVG), NQ 1m, NY time.

Mechanical rules (see ICT_IFVG_CANDICE.md for the video timestamps):
  Kill zones: London 02:00-05:00 ET, New York 09:00-11:00 ET. A sweep before the zone starts is ignored.
  Liquidity pools:
     London: Asia high/low (20:00-00:00), previous day high/low (Globex day 18:00-17:00)
     NY    : + London high/low (02:00-05:00)
  Setup (long; short is the mirror):
     1. a bar inside the kill zone trades below a sell-side pool (sweep)
     2. bearish FVGs exist in the leg (3-candle gap: high[k] < low[k-2]) formed from 15 bars before the sweep
     3. within 30 bars of the sweep a bullish candle CLOSES above the top of the latest bearish FVG
        by more than `margin` points  -> valid IFVG -> market entry at that close
  Stop: below the lowest low since the sweep (-1 pt). Max stop London 25 / NY 40 -> else no trade.
  Target: 2R (min of her 1:2), or 'liq' = nearest opposite pool that is >= 2R away (else 2R).
  One trade per side per session. Same-bar stop+target -> stop. Cost in points per round trip.
"""
import numpy as np, pandas as pd

df = pd.read_pickle("nq1m.pkl")
t = df.t
O, H, L, C = (df[k].to_numpy() for k in "ohlc")
mins = (t.dt.hour * 60 + t.dt.minute).to_numpy()
dates = t.dt.date.to_numpy()
N = len(df)
kd = pd.Series(np.arange(N), index=pd.MultiIndex.from_arrays([dates, mins])).to_dict()
# trading day = Globex day starting 18:00 ET
tday = (t + pd.Timedelta(hours=6)).dt.date.to_numpy()
day_idx = pd.Series(np.arange(N)).groupby(tday).agg(["first", "last"])
tdays = list(day_idx.index)


def rng_hl(a, b):
    if a is None or b is None or b <= a: return None
    return H[a:b].max(), L[a:b].min()


def idx_at(d, m, fwd=True):
    for k in range(0, 15):
        mm = m + k if fwd else m - k
        i = kd.get((d, mm))
        if i is not None: return i
    return None


def resolve(i, side, sl, tp, cost, last):
    e = C[i]
    for j in range(i + 1, min(last, N)):
        if side > 0:
            if L[j] <= e - sl: return -sl - cost, j
            if H[j] >= e + tp: return tp - cost, j
        else:
            if H[j] >= e + sl: return -sl - cost, j
            if L[j] <= e - tp: return tp - cost, j
    j = min(last, N) - 1
    return side * (C[j] - e) - cost, j


def run(session="london", target="2R", rr=2.0, margin=1.0, cap=None, cost=1.0,
        window=30, random_dir=False, seed=0, body_mult=0.0):
    rng = np.random.default_rng(seed)
    if cap is None: cap = 25.0 if session == "london" else 40.0
    out = []
    for n, td in enumerate(tdays[2:], start=2):
        prev = tdays[n - 1]
        d = td  # calendar date of the trading day (after 18:00 it is the next date)
        f, l_ = day_idx.loc[prev, "first"], day_idx.loc[prev, "last"] + 1
        pdh, pdl = H[f:l_].max(), L[f:l_].min()
        prevcal = pd.Timestamp(d) - pd.Timedelta(days=1)
        a0 = idx_at(prevcal.date(), 20 * 60); a1 = idx_at(d, 0)
        asia = rng_hl(a0, a1)
        if asia is None: continue
        g0 = day_idx.loc[td, "first"]
        # (pool level, index from which it must still be untouched until the kill zone opens)
        P_hi, P_lo = [(pdh, g0), (asia[0], a1)], [(pdl, g0), (asia[1], a1)]
        if session == "london":
            s0, s1 = idx_at(d, 120), idx_at(d, 300, fwd=False)
        else:
            l0, l1 = idx_at(d, 120), idx_at(d, 300)
            lon = rng_hl(l0, l1)
            if lon is None: continue
            P_hi.append((lon[0], l1)); P_lo.append((lon[1], l1))
            s0, s1 = idx_at(d, 540), idx_at(d, 660, fwd=False)
        if s0 is None or s1 is None or s1 <= s0: continue
        # a pool already run before the kill zone is no longer liquidity
        pools_hi = [p for p, k in P_hi if k >= s0 or H[k:s0].max() < p]
        pools_lo = [p for p, k in P_lo if k >= s0 or L[k:s0].min() > p]
        last = s1 + 180
        done = {1: False, -1: False}
        swept = {1: None, -1: None}   # side to trade -> sweep bar
        for i in range(s0, s1 + 1):
            if swept[1] is None and pools_lo and L[i] < max(pools_lo): swept[1] = i
            if swept[-1] is None and pools_hi and H[i] > min(pools_hi): swept[-1] = i
            for side in (1, -1):
                sb = swept[side]
                if sb is None or done[side] or i <= sb or i - sb > window: continue
                # latest opposite FVG in the leg
                top = None
                for k in range(i - 1, max(sb - 15, 2) - 1, -1):
                    if side > 0 and H[k] < L[k - 2]:   # bearish FVG: gap between H[k] and L[k-2]
                        top = L[k - 2]; break
                    if side < 0 and L[k] > H[k - 2]:   # bullish FVG
                        top = H[k - 2]; break
                if top is None: continue
                body = abs(C[i] - O[i])
                if body_mult and body < body_mult * np.median(np.abs(C[i - 20:i] - O[i - 20:i])): continue
                if side > 0 and not (C[i] > O[i] and C[i] > top + margin): continue
                if side < 0 and not (C[i] < O[i] and C[i] < top - margin): continue
                ext = L[sb:i + 1].min() if side > 0 else H[sb:i + 1].max()
                sl = abs(C[i] - ext) + 1.0
                if sl > cap: continue
                sl = max(sl, 5.0)
                tp = rr * sl
                if target == "liq":
                    cand = [p - C[i] for p in pools_hi] if side > 0 else [C[i] - p for p in pools_lo]
                    cand = [x for x in cand if x >= rr * sl and x <= 6 * sl]
                    if cand: tp = min(cand)
                sd = rng.choice([-1, 1]) if random_dir else side
                r, j = resolve(i, sd, sl, tp, cost, last)
                out.append((d, session, sd, sl, tp, r, r / sl, i, j))
                done[side] = True
    return pd.DataFrame(out, columns=["date", "sess", "side", "sl", "tp", "pts", "R", "i", "j"])


def summ(tr, label):
    if len(tr) == 0: return dict(label=label, n=0)
    pf = lambda x: round(x.pts[x.pts > 0].sum() / max(1e-9, -x.pts[x.pts < 0].sum()), 2)
    y = pd.to_datetime(tr.date).dt.year
    return dict(label=label, n=len(tr), win=round((tr.pts > 0).mean() * 100, 1), pf=pf(tr),
                avgR=round(tr.R.mean(), 3), sumR=round(tr.R.sum(), 1), avg_sl=round(tr.sl.mean(), 1),
                dev_pf=pf(tr[y <= 2023]), hold_pf=pf(tr[y >= 2024]))


if __name__ == "__main__":
    rows = []
    for sess in ("london", "ny"):
        for c in (0.0, 1.0):
            for tg in ("2R", "liq"):
                rows.append(summ(run(sess, target=tg, cost=c), f"{sess} {tg} c={c}"))
            rows.append(summ(run(sess, cost=c, body_mult=1.5), f"{sess} 2R displacement-body c={c}"))
            rows.append(summ(run(sess, cost=c, random_dir=True), f"{sess} RANDOM dir c={c}"))
    print(pd.DataFrame(rows).to_string(index=False))
