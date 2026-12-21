"""NitroTrades (Mike Bubayan) - CRT, Candle Range Theory. Rules from video 7.
  TF       : 15m / 30m / 1H clock-aligned candles; play the FIRST CRT of the day on any of the three.
  C1       : any candle -> mark its high/low (rolls forward until a setup forms).
  C2       : sweeps C1 low (long) / high (short) and its body closes back inside C1's range.
  Entry    : C3 breaks C2's high (long) - stop order at C2 high ("direct break"), or
             "re-break": after the first break price pulls back (a 1m close back below C2 high) and breaks it again.
  Target   : C1 high (long) / C1 low (short).   Stop: whatever distance makes RR = 1.5 (not a level).
  Session  : C2 must close 09:30-12:00 ET (NY); 1-2 trades a day; flat at 16:00.
  Bias     : 1H - only longs after the market took an extreme 1H low and reversed; mechanised two ways:
             'bos'   = 1H fractal break-of-structure direction
             'sweep' = last 1H event was a sweep+reclaim of a confirmed swing low (long) / high (short)
  Optional : skip Mondays.  Cost 1 NQ point per trade.
Usage: python crt.py
"""
import numpy as np, pandas as pd

m1 = pd.read_pickle("nq1m.pkl").set_index("t")
T = m1.index; O1, H1, L1, C1 = (m1[k].to_numpy() for k in "ohlc")


def rs(rule):
    return m1.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()


TFS = {"15min": rs("15min"), "30min": rs("30min"), "1h": rs("1h")}
h1 = TFS["1h"]; Hh, Lh, Ch = h1.h.to_numpy(), h1.l.to_numpy(), h1.c.to_numpy(); N = len(h1)
bos = np.zeros(N, int); swp = np.zeros(N, int)
sh = sl = np.nan; cur = 0; lsh = lsl = np.nan; bias_s = 0
for i in range(N):
    j = i - 2
    if j >= 2:
        if Hh[j] == Hh[j - 2:j + 3].max(): sh = lsh = Hh[j]
        if Lh[j] == Lh[j - 2:j + 3].min(): sl = lsl = Lh[j]
    if not np.isnan(sh) and Ch[i] > sh: cur = 1; sh = np.nan
    elif not np.isnan(sl) and Ch[i] < sl: cur = -1; sl = np.nan
    bos[i] = cur
    if not np.isnan(lsl) and Lh[i] < lsl and Ch[i] > lsl: bias_s = 1; lsl = np.nan
    elif not np.isnan(lsh) and Hh[i] > lsh and Ch[i] < lsh: bias_s = -1; lsh = np.nan
    elif not np.isnan(lsl) and Ch[i] < lsl: bias_s = -1   # broke through and kept dumping
    elif not np.isnan(lsh) and Ch[i] > lsh: bias_s = 1
    swp[i] = bias_s
h1_close = h1.index + pd.Timedelta("1h")


def bias_at(t, mode):
    if mode == "none": return 0
    k = h1_close.searchsorted(t, side="right") - 1
    return (bos if mode == "bos" else swp)[k] if k >= 0 else 0


# all CRT signals: (c2_close_time, tf, side, c1h, c1l, c2h, c2l, c3_end)
sig = []
for tf, x in TFS.items():
    dt = pd.Timedelta(tf)
    o, h, l, c = (x[k].to_numpy() for k in "ohlc"); idx = x.index
    for i in range(1, len(x)):
        if idx[i] - idx[i - 1] != dt: continue
        t_close = idx[i] + dt
        mm = t_close.hour * 60 + t_close.minute
        if not (9 * 60 + 30 < mm <= 12 * 60): continue
        body_lo, body_hi = min(o[i], c[i]), max(o[i], c[i])
        if l[i] < l[i - 1] and body_lo > l[i - 1] and body_hi < h[i - 1]:
            sig.append((t_close, tf, 1, h[i - 1], l[i - 1], h[i], l[i], t_close + dt))
        if h[i] > h[i - 1] and body_hi < h[i - 1] and body_lo > l[i - 1]:
            sig.append((t_close, tf, -1, h[i - 1], l[i - 1], h[i], l[i], t_close + dt))
sig = pd.DataFrame(sig, columns=["t", "tf", "side", "c1h", "c1l", "c2h", "c2l", "c3end"]).sort_values(["t", "tf"])
sig["day"] = sig.t.dt.date


def simulate(s, side, mode, rr=1.5, cost=1.0, rand_side=None):
    lvl = s.c2h if side > 0 else s.c2l
    tp = s.c1h if side > 0 else s.c1l
    a = T.searchsorted(s.t); z = T.searchsorted(s.c3end)
    if a >= len(T): return None
    if mode == "direct":
        k = next((k for k in range(a, min(z, len(T))) if (H1[k] >= lvl if side > 0 else L1[k] <= lvl)), None)
        if k is None: return None
        e = max(lvl, O1[k]) if side > 0 else min(lvl, O1[k])
    else:  # re-break
        k1 = next((k for k in range(a, min(z, len(T))) if (H1[k] >= lvl if side > 0 else L1[k] <= lvl)), None)
        if k1 is None: return None
        kp = next((k for k in range(k1, min(z, len(T))) if (C1[k] < lvl if side > 0 else C1[k] > lvl)), None)
        if kp is None: return None
        k = next((k for k in range(kp + 1, min(z, len(T))) if (H1[k] >= lvl if side > 0 else L1[k] <= lvl)), None)
        if k is None: return None
        e = lvl
    reward = (tp - e) * side
    if reward <= 2.0: return None
    risk = reward / rr
    sd = side if rand_side is None else rand_side
    stop = e - sd * risk; tgt = e + sd * reward
    flat = T.searchsorted(pd.Timestamp(s.day).tz_localize("America/New_York") + pd.Timedelta("16h"))
    # entry bar: stop first if both touched, and check only after entry price
    px = None
    for j in range(k, min(flat, len(T))):
        hi, lo = (H1[j], L1[j]) if j > k else (C1[j], C1[j])  # entry bar: path before the fill is unknown, use its close
        if sd > 0:
            if lo <= stop: px = stop; break
            if hi >= tgt: px = tgt; break
        else:
            if hi >= stop: px = stop; break
            if lo <= tgt: px = tgt; break
    if px is None: px = C1[min(flat, len(T)) - 1]
    pts = sd * (px - e) - cost
    return dict(t=s.t, tf=s.tf, side=sd, risk=risk, R=pts / risk, exit_t=T[j])


def run(mode="direct", bias="none", per_day=1, skip_mon=False, tfs=("15min", "30min", "1h"), rand=False, seed=0, rr=1.5):
    rng = np.random.default_rng(seed); out = []
    for day, g in sig[sig.tf.isin(tfs)].groupby("day"):
        if skip_mon and pd.Timestamp(day).dayofweek == 0: continue
        n = 0; busy = None
        for s in g.itertuples():
            if n >= per_day: break
            if busy is not None and s.t < busy: continue
            b = bias_at(s.t, bias)
            if bias != "none" and b != s.side: continue
            r = simulate(s, s.side, mode, rr=rr, rand_side=(rng.choice([-1, 1]) if rand else None))
            if r is None: continue
            out.append(r); n += 1; busy = r["exit_t"]
    return pd.DataFrame(out)


def st(tr, lab):
    if len(tr) == 0: return dict(label=lab, n=0)
    pf = lambda x: round(x.R[x.R > 0].sum() / max(1e-9, -x.R[x.R < 0].sum()), 2) if len(x) else np.nan
    y = tr.t.dt.year
    return dict(label=lab, n=len(tr), win=round((tr.R > 0).mean() * 100, 1), pf=pf(tr), avgR=round(tr.R.mean(), 3),
                sumR=round(tr.R.sum(), 1), risk=round(tr.risk.median(), 1), dev=pf(tr[y <= 2023]), hold=pf(tr[y >= 2024]))


if __name__ == "__main__":
    rows = []
    for mode in ["direct", "rebreak"]:
        for bias in ["none", "bos", "sweep"]:
            rows.append(st(run(mode, bias), f"{mode:7s} bias={bias}"))
    rows.append(st(run("rebreak", "sweep", skip_mon=True), "rebreak sweep, skip Mon"))
    rows.append(st(run("rebreak", "sweep", per_day=2), "rebreak sweep, 2/day"))
    for tf in ["15min", "30min", "1h"]:
        rows.append(st(run("rebreak", "sweep", tfs=(tf,)), f"rebreak sweep, {tf} only"))
    rows.append(st(run("direct", "none", rr=1.0), "direct none RR1.0"))
    for lab, kw in [("direct none", dict(mode="direct")), ("rebreak sweep", dict(mode="rebreak", bias="sweep"))]:
        pfs = [st(run(rand=True, seed=k, **kw), "")["pf"] for k in range(10)]
        rows.append(dict(label=f"RANDOM {lab}: mean {np.mean(pfs):.2f} [{min(pfs)}-{max(pfs)}]"))
    print(pd.DataFrame(rows).to_string(index=False))
    b = run("rebreak", "sweep"); y = b.t.dt.year
    print(b.groupby(y).apply(lambda x: f"n={len(x)} win={(x.R>0).mean()*100:.0f}% pf={x.R[x.R>0].sum()/-x.R[x.R<0].sum():.2f}").to_dict())
    b = run("direct", "none"); y = b.t.dt.year
    print(b.groupby(y).apply(lambda x: f"n={len(x)} win={(x.R>0).mean()*100:.0f}% pf={x.R[x.R>0].sum()/-x.R[x.R<0].sum():.2f}").to_dict())
