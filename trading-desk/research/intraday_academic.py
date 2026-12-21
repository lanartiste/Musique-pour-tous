"""Evidence-based intraday strategies on NQ (histdata NSXUSD 1m, 2021-2026), max 2 trades/day.
1 ORB5   (Zarattini & Aziz 2023): first 5m RTH candle; green -> long at 09:35, red -> short; doji skip.
          Stop = other end of the candle. Target = k x risk (10R in paper) else exit 15:59.
2 MOM    (Gao, Han, Li & Zhou 2018, JFE): r1 = prev 16:00 close -> 10:00. Trade sign(r1) from 15:30 to 15:59.
3 NOISE  (Zarattini, Aziz & Barbon 2024): sigma(t) = 14-day mean of |close(t)/open-1| at the same minute.
          Upper band = max(open, prev close) x (1+sigma), lower = min(open, prev close) x (1-sigma).
          Check at :00/:30 from 10:00; close above upper -> long, below lower -> short.
          Stop = max(band, VWAP) for longs (min for shorts), re-checked every 30 min; exit 15:59. Max 2 entries/day.
Cost 1 NQ point per round trip. Random baseline flips direction at identical entries.
"""
import numpy as np, pandas as pd

import os
m = pd.read_pickle(os.environ.get("DATA", "nq1m.pkl")).set_index("t")
m = m[m.index.dayofweek < 5]
rth = m.between_time("09:30", "15:59").copy()
rth["d"] = rth.index.date
COST = float(os.environ.get("COST", "1.0"))
days = sorted(set(rth.d))
g_all = {d: g for d, g in rth.groupby("d")}
close16 = {d: g.c.iloc[-1] for d, g in g_all.items() if g.index[-1].hour == 15 and g.index[-1].minute >= 58}


def sim_path(g, k0, side, e, stop, tgt):
    """walk 1m bars from index k0 (entry at open of k0); stop first if both in bar; exit last close."""
    H, L, C = g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()
    for j in range(k0, len(g)):
        if side > 0:
            if L[j] <= stop: return stop - e
            if tgt is not None and H[j] >= tgt: return tgt - e
        else:
            if H[j] >= stop: return e - stop
            if tgt is not None and L[j] <= tgt: return e - tgt
    return side * (C[-1] - e)


def orb(k=10.0, rand=False, seed=0):
    rng = np.random.default_rng(seed); out = []
    for d in days:
        g = g_all[d]
        if len(g) < 380 or g.index[0].strftime("%H:%M") != "09:30": continue
        f = g.iloc[:5]; o, c, h, l = f.o.iloc[0], f.c.iloc[-1], f.h.max(), f.l.min()
        if c == o: continue
        side = 1 if c > o else -1
        if rand: side = rng.choice([-1, 1])
        e = g.o.iloc[5]; stop = l if side > 0 else h
        risk = (e - stop) * side
        if risk <= 1: continue
        tgt = e + side * k * risk if k else None
        p = sim_path(g, 5, side, e, stop, tgt) - COST
        out.append((g.index[5], "ORB", side, p, p / risk, risk))
    return pd.DataFrame(out, columns=["t", "strat", "side", "pts", "R", "risk"])


def mom(rand=False, seed=0, thr=0.0):
    rng = np.random.default_rng(seed); out = []
    for i in range(1, len(days)):
        d, pd_ = days[i], days[i - 1]
        if pd_ not in close16: continue
        g = g_all[d]
        try:
            p10 = g.c.at_time("09:59").iloc[0]; e = g.o.at_time("15:30").iloc[0]
        except IndexError:
            continue
        r1 = p10 / close16[pd_] - 1
        if abs(r1) <= thr: continue
        side = 1 if r1 > 0 else -1
        if rand: side = rng.choice([-1, 1])
        p = side * (g.c.iloc[-1] - e) - COST
        out.append((g.index[0].replace(hour=15, minute=30), "MOM", side, p, np.nan, np.nan))
    return pd.DataFrame(out, columns=["t", "strat", "side", "pts", "R", "risk"])


# noise area: minute-of-day move from open
mins = np.arange(0, 390)
mv = {}
for d in days:
    g = g_all[d]
    if len(g) < 385 or g.index[0].strftime("%H:%M") != "09:30": continue
    s = (g.c / g.o.iloc[0] - 1).abs()
    s.index = (g.index.hour * 60 + g.index.minute - 570)
    mv[d] = s.reindex(mins)
MV = pd.DataFrame(mv).T.sort_index()
SIG = MV.rolling(14, min_periods=10).mean().shift(1)


def noise(max_trades=2, rand=False, seed=0, vm=1.0):
    rng = np.random.default_rng(seed); out = []
    for i in range(1, len(days)):
        d, pd_ = days[i], days[i - 1]
        if d not in SIG.index or pd_ not in close16 or SIG.loc[d].isna().all(): continue
        g = g_all[d]; O0 = g.o.iloc[0]; pc = close16[pd_]
        sig = SIG.loc[d].to_numpy()
        tp = (g.h + g.l + g.c) / 3; vw = tp.expanding().mean().to_numpy()  # no volume in CFD: TWAP proxy
        C = g.c.to_numpy(); H, L = g.h.to_numpy(), g.l.to_numpy()
        mod = (g.index.hour * 60 + g.index.minute - 570).to_numpy()
        n = 0; pos = 0; e = None; side0 = 0
        for j in range(len(g)):
            if mod[j] >= 389: break
            up = max(O0, pc) * (1 + vm * sig[mod[j]]); dn = min(O0, pc) * (1 - vm * sig[mod[j]])
            if pos != 0:
                if (pos > 0 and L[j] <= stop) or (pos < 0 and H[j] >= stop):
                    p = pos * (stop - e) - COST; out.append((t0, "NOISE", pos, p, np.nan, np.nan)); pos = 0
                    continue
            if mod[j] >= 30 and (mod[j] + 1) % 30 == 0:  # bar closing at :00/:30
                if pos != 0:
                    stop = max(up, vw[j]) if pos > 0 else min(dn, vw[j])
                    if (pos > 0 and C[j] < stop) or (pos < 0 and C[j] > stop):
                        p = pos * (C[j] - e) - COST; out.append((t0, "NOISE", pos, p, np.nan, np.nan)); pos = 0
                elif n < max_trades:
                    s = 1 if C[j] > up else (-1 if C[j] < dn else 0)
                    if s:
                        if rand: s = rng.choice([-1, 1])
                        pos = s; e = C[j]; t0 = g.index[j]; n += 1
                        stop = max(up, vw[j]) if s > 0 else min(dn, vw[j])
                        if (s > 0 and stop >= e) or (s < 0 and stop <= e): stop = e - s * e * 0.002
        if pos != 0:
            p = pos * (C[-1] - e) - COST; out.append((t0, "NOISE", pos, p, np.nan, np.nan))
    return pd.DataFrame(out, columns=["t", "strat", "side", "pts", "R", "risk"])


def st(tr, lab):
    if len(tr) == 0: return dict(label=lab, n=0)
    x = tr.pts; y = tr.t.dt.year
    pf = lambda z: round(z[z > 0].sum() / max(1e-9, -z[z < 0].sum()), 2) if len(z) else np.nan
    daily = tr.groupby(tr.t.dt.date).pts.sum()
    sharpe = daily.mean() / daily.std() * np.sqrt(252) if daily.std() > 0 else np.nan
    eq = daily.cumsum(); dd = (eq - eq.cummax()).min()
    return dict(label=lab, n=len(tr), win=round((x > 0).mean() * 100, 1), pf=pf(x), pts=round(x.sum()),
                sharpe=round(sharpe, 2), maxDD_pts=round(dd), dev=pf(x[y <= 2023]), hold=pf(x[y >= 2024]))


if __name__ == "__main__":
    rows = []
    for k in [10.0, 3.0, 2.0, None]:
        rows.append(st(orb(k=k), f"ORB5 target={k}R" if k else "ORB5 EOD exit"))
    rows.append(st(mom(), "MOM 15:30-16:00"))
    rows.append(st(noise(), "NOISE max 2/day"))
    rows.append(st(noise(max_trades=1), "NOISE max 1/day"))
    for lab, fn in [("ORB10R", lambda **k: orb(k=10.0, **k)), ("MOM", mom), ("NOISE", noise)]:
        pfs = [st(fn(rand=True, seed=s), "")["pf"] for s in range(10)]
        rows.append(dict(label=f"RANDOM {lab}: mean {np.mean(pfs):.2f} [{min(pfs)}-{max(pfs)}]"))
    print(pd.DataFrame(rows).to_string(index=False))
    for lab, tr in [("ORB10R", orb(10.0)), ("MOM", mom()), ("NOISE", noise())]:
        print(lab, tr.groupby(tr.t.dt.year).pts.apply(lambda z: f"n={len(z)} pf={z[z>0].sum()/-z[z<0].sum():.2f} pts={z.sum():.0f}").to_dict())
