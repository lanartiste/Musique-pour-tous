"""Top-down supply & demand (TPG / 'Market Mechanics' framework) on NQ.
HTF 4H = trend (structure).  MTF 1H = direction now (internal structure) + POI (order-block style zone).
LTF 5m = entry confirmation (break of structure inside/after the zone touch).  Min 1:2.

Zone: on a 1H break of structure (close beyond the last confirmed fractal swing), the zone is the
last opposite-colour 1H candle before the impulse leg (demand = last bearish candle before a bullish BOS).
Valid while 1H structure keeps that side, until first trade, until price closes through it, max 5 days.
Entry: 5m low touches a demand zone -> within 12 x 5m bars a 5m bullish BOS (close above the latest
confirmed 5m swing high) while no 5m close below the zone -> buy at close.
Stop: below min(zone low, lowest low since touch) - 2 pts.  Target 2R.  Shorts mirror.
Trading hours 02:00-16:00 ET.  Cost 1 pt.  Variants: with/without 4H agreement, random direction."""
import numpy as np, pandas as pd
m1 = pd.read_pickle("nq1m.pkl").set_index("t")


def rs(rule):
    x = m1.resample(rule, label="left", closed="left", origin="epoch").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    return x


def structure(x, n=2):
    """returns per-bar dir after close, last swing hi/lo (confirmed n bars later), and BOS events"""
    H, L, C = x.h.to_numpy(), x.l.to_numpy(), x.c.to_numpy()
    N = len(x); d = np.zeros(N, int); sh = sl = np.nan; shi = sli = -1
    bos = []  # (bar, dir, swing_extreme_index_of_leg_start)
    cur = 0
    for i in range(N):
        j = i - n
        if j >= n:
            if H[j] == H[j - n:j + n + 1].max(): sh, shi = H[j], j
            if L[j] == L[j - n:j + n + 1].min(): sl, sli = L[j], j
        if not np.isnan(sh) and C[i] > sh and cur != 2:
            if cur != 1 or True:
                bos.append((i, 1)); cur = 1; sh = np.nan
        elif not np.isnan(sl) and C[i] < sl:
            bos.append((i, -1)); cur = -1; sl = np.nan
        d[i] = cur
    return d, bos


h4, h1, m5 = rs("4h"), rs("1h"), rs("5min")
d4, _ = structure(h4)
d1, bos1 = structure(h1)
# map dirs to 5m timeline (value known after the higher bar closes)
def to5(x, d, rule):
    s = pd.Series(d, index=x.index + pd.Timedelta(rule))
    return s.reindex(m5.index, method="ffill").fillna(0).to_numpy()
D4 = to5(h4, d4, "4h"); D1 = to5(h1, d1, "1h")
O1, H1, L1, C1 = (h1[k].to_numpy() for k in "ohlc")
zones = []  # (available_from_ts, side, lo, hi)
for i, side in bos1:
    # leg start = extreme between previous 30 bars
    a = max(0, i - 30)
    if side > 0:
        k0 = a + int(np.argmin(L1[a:i + 1]))
        cand = [k for k in range(k0, max(a, k0 - 6) - 1, -1) if C1[k] < O1[k]]
    else:
        k0 = a + int(np.argmax(H1[a:i + 1]))
        cand = [k for k in range(k0, max(a, k0 - 6) - 1, -1) if C1[k] > O1[k]]
    if not cand: continue
    k = cand[0]
    zones.append((h1.index[i] + pd.Timedelta("1h"), side, L1[k], H1[k]))
zones.sort()

O5, H5, L5, C5 = (m5[k].to_numpy() for k in "ohlc")
T5 = m5.index; tmin = (T5.hour * 60 + T5.minute).to_numpy()
N5 = len(m5)
# 5m fractal swings (confirmed 2 bars later)
sw_h = np.full(N5, np.nan); sw_l = np.full(N5, np.nan); lh = ll = np.nan
for i in range(N5):
    j = i - 2
    if j >= 2:
        if H5[j] == H5[j - 2:j + 3].max(): lh = H5[j]
        if L5[j] == L5[j - 2:j + 3].min(): ll = L5[j]
    sw_h[i], sw_l[i] = lh, ll
zpos = np.searchsorted(T5, [z[0] for z in zones])


def run(htf=False, rr=2.0, cost=1.0, rand=False, seed=0, maxsl=100):
    rng = np.random.default_rng(seed); out = []; active = []; zi = 0; busy = -1
    for i in range(N5):
        while zi < len(zones) and zpos[zi] <= i:
            t0, side, lo, hi = zones[zi]; active.append([side, lo, hi, i, None]); zi += 1
        keep = []
        for z in active:
            side, lo, hi, born, touch = z
            if i - born > 5 * 288 or D1[i] != side: continue
            if (side > 0 and C5[i] < lo) or (side < 0 and C5[i] > hi): continue  # broken
            if touch is None:
                if (side > 0 and L5[i] <= hi) or (side < 0 and H5[i] >= lo): z[4] = i
                keep.append(z); continue
            if i - touch > 12: continue
            ok_time = 120 <= tmin[i] < 960
            trig = (side > 0 and C5[i] > sw_h[i - 1] and C5[i - 1] <= sw_h[i - 1]) or \
                   (side < 0 and C5[i] < sw_l[i - 1] and C5[i - 1] >= sw_l[i - 1])
            if trig and ok_time and i > busy and (not htf or D4[i] == side):
                e = C5[i]
                ext = min(lo, L5[touch:i + 1].min()) if side > 0 else max(hi, H5[touch:i + 1].max())
                sl = abs(e - ext) + 2.0
                if sl <= maxsl:
                    sd = rng.choice([-1, 1]) if rand else side
                    tp = rr * sl; r = None
                    for j in range(i + 1, min(i + 2000, N5)):
                        if sd > 0:
                            if L5[j] <= e - sl: r = -sl; break
                            if H5[j] >= e + tp: r = tp; break
                        else:
                            if H5[j] >= e + sl: r = -sl; break
                            if L5[j] <= e - tp: r = tp; break
                    if r is None: r = sd * (C5[j] - e)
                    out.append((T5[i], sd, sl, (r - cost) / sl, r - cost)); busy = j
                continue  # zone used
            keep.append(z)
        active = keep
    return pd.DataFrame(out, columns=["t", "side", "sl", "R", "pts"])


def s(tr, lab):
    if len(tr) == 0: return dict(label=lab, n=0)
    pf = lambda x: round(x.pts[x.pts > 0].sum() / max(1e-9, -x.pts[x.pts < 0].sum()), 2)
    y = tr.t.dt.year
    return dict(label=lab, n=len(tr), win=round((tr.pts > 0).mean() * 100, 1), pf=pf(tr), avgR=round(tr.R.mean(), 3),
                sumR=round(tr.R.sum(), 1), avg_sl=round(tr.sl.mean(), 1), dev_pf=pf(tr[y <= 2023]), hold_pf=pf(tr[y >= 2024]))


if __name__ == "__main__":
    rows = [s(run(), "1H dir + zone + 5m BOS"), s(run(htf=True), "+ 4H agrees"),
            s(run(cost=0.0), "no cost"), s(run(rr=3.0), "RR 3"), s(run(rr=1.5), "RR 1.5")]
    rd = [s(run(rand=True, seed=k), "")["pf"] for k in range(10)]
    rows.append(dict(label=f"RANDOM 10 seeds pf mean={np.mean(rd):.2f} min={min(rd)} max={max(rd)}"))
    print(pd.DataFrame(rows).to_string(index=False))
    b = run(); b["y"] = b.t.dt.year
    print(b.groupby("y").apply(lambda x: f"n={len(x)} pf={x.pts[x.pts>0].sum()/-x.pts[x.pts<0].sum():.2f} R={x.R.sum():.1f}").to_dict())
