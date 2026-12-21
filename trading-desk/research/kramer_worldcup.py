"""Chris Kramer (Robbins World Cup) - value-up/down structure + fib discount outside value + absorption & failed retest.
Rules coded (video 6):
  Environment : 1H market structure (fractal BOS) up -> longs only, down -> shorts only. (GEX regime: no options data, not used.)
  Location    : leg = last confirmed 1H swing low -> running high (long). Zone = fib 0.705-0.886 retracement.
                Zone must sit outside (below) the previous RTH session value area (70%); a 5m close beyond 0.886 kills the day's side.
  Confirmation: 5m bar A tags the zone (low <= 0.705) and closes bullish (absorption; with delta data also needs delta < 0).
                Then sellers fail higher: a later bar whose low stays above A.low, dips below its open, and closes bullish -> long at close.
                A break of A.low before that resets.
  Stop        : below the failed-sellers low (that bar's low) - buffer.  Target: 1.5R / 2R / prior swing high.
  Session     : entries 09:30-11:00 ET only, flat 16:00, max 2 trades/day, stop after 2 losses.
Usage: python kramer.py nq | btc
"""
import sys, numpy as np, pandas as pd

MODE = sys.argv[1] if len(sys.argv) > 1 else "nq"
if MODE == "nq":
    m1 = pd.read_pickle("nq1m.pkl").set_index("t"); m1["d"] = np.nan; m1["v"] = np.nan
    BIN, BUF, COST = 5.0, 2.0, (lambda p: 1.0)
else:
    b = pd.read_pickle(sys.argv[2] if len(sys.argv) > 2 else "../of/btc_of_1m.pkl"); b.index = b.index.tz_convert("America/New_York")
    m1 = b[["o", "h", "l", "c"]].copy(); m1["d"] = b.bv - b.sv; m1["v"] = b.bv + b.sv
    BIN, BUF, COST = 50.0, None, (lambda p: p * 0.0001)  # 0.01% round trip


def rs(rule):
    return m1.resample(rule, label="left", closed="left", origin="epoch" if rule != "5min" else "start_day").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "d": "sum", "v": "sum"}).dropna(subset=["o"])


h1, m5 = rs("1h"), rs("5min")
# 1H structure + confirmed swing points (time they become known)
H, L, C = h1.h.to_numpy(), h1.l.to_numpy(), h1.c.to_numpy(); N = len(h1)
dir1 = np.zeros(N, int); swl = np.full(N, np.nan); swh = np.full(N, np.nan); swl_t = np.full(N, -1); swh_t = np.full(N, -1)
sh = sl = np.nan; cur = 0; lsl = lsh = np.nan; lslt = lsht = -1
for i in range(N):
    j = i - 2
    if j >= 2:
        if H[j] == H[j - 2:j + 3].max(): sh = H[j]; lsh, lsht = H[j], j
        if L[j] == L[j - 2:j + 3].min(): sl = L[j]; lsl, lslt = L[j], j
    if not np.isnan(sh) and C[i] > sh: cur = 1; sh = np.nan
    elif not np.isnan(sl) and C[i] < sl: cur = -1; sl = np.nan
    dir1[i] = cur; swl[i], swl_t[i], swh[i], swh_t[i] = lsl, lslt, lsh, lsht
h1t = h1.index + pd.Timedelta("1h")  # known at close

# previous RTH value area
rth = m1.between_time("09:30", "15:59")
va = {}
for day, g in rth.groupby(rth.index.date):
    px = np.floor(g.c.to_numpy() / BIN) * BIN
    w = np.ones(len(g)) if MODE == "nq" else g.v.to_numpy()
    s = pd.Series(w).groupby(px).sum().sort_index()
    poc = s.idxmax(); tot = s.sum(); lv = list(s.index); k = lv.index(poc); lo = hi = k; acc = s.iloc[k]
    while acc < 0.7 * tot:
        up = s.iloc[hi + 1] if hi + 1 < len(s) else -1; dn = s.iloc[lo - 1] if lo > 0 else -1
        if up >= dn: hi += 1; acc += up
        else: lo -= 1; acc += dn
    va[day] = (lv[lo], lv[hi] + BIN, poc)
days = sorted(va)
prev_va = {days[i]: va[days[i - 1]] for i in range(1, len(days))}

M1 = m1[["o", "h", "l", "c"]]
m1_idx = M1.index; m1_h = M1.h.to_numpy(); m1_l = M1.l.to_numpy(); m1_c = M1.c.to_numpy()


def exit_trade(t_entry, side, e, stop, tgt, t_flat):
    a = m1_idx.searchsorted(t_entry); z = m1_idx.searchsorted(t_flat)
    for k in range(a, z):
        if side > 0:
            if m1_l[k] <= stop: return stop, m1_idx[k]
            if m1_h[k] >= tgt: return tgt, m1_idx[k]
        else:
            if m1_h[k] >= stop: return stop, m1_idx[k]
            if m1_l[k] <= tgt: return tgt, m1_idx[k]
    k = max(a, z - 1); return m1_c[k], m1_idx[k]


def run(tgt_mode="2R", strict_va=True, use_delta=False, rand=False, seed=0, use_va=True, wick=0.0):
    rng = np.random.default_rng(seed); out = []
    m5r = m5.between_time("09:30", "10:55")
    for day, g in m5r.groupby(m5r.index.date):
        if day not in prev_va: continue
        val, vah, poc = prev_va[day]
        t0 = g.index[0]; k1 = h1t.searchsorted(t0, side="right") - 1
        if k1 < 5: continue
        d = dir1[k1]
        if d == 0: continue
        # leg
        if d > 0:
            if swl_t[k1] < 0: continue
            anchor = swl[k1]; ext = h1.h.iloc[swl_t[k1]:k1 + 1].max()
        else:
            if swh_t[k1] < 0: continue
            anchor = swh[k1]; ext = h1.l.iloc[swh_t[k1]:k1 + 1].min()
        pre = m1.loc[h1t[k1]:t0 - pd.Timedelta("1min")]
        if len(pre): ext = max(ext, pre.h.max()) if d > 0 else min(ext, pre.l.min())
        trades = losses = 0; A = None; dead = False; busy_until = t0; touched = False
        O, Hh, Ll, Cc, D = (g[k].to_numpy() for k in ("o", "h", "l", "c", "d"))
        for i in range(len(g)):
            rng_ = ext - anchor if d > 0 else anchor - ext
            if rng_ <= 0: break
            l705 = ext - 0.705 * rng_ * d; l886 = ext - 0.886 * rng_ * d
            if not touched:  # extend leg until zone is reached
                if d > 0 and Hh[i] > ext: ext = Hh[i]; continue
                if d < 0 and Ll[i] < ext: ext = Ll[i]; continue
            if use_va:
                edge = l705 if strict_va else l886
                if (d > 0 and edge >= val) or (d < 0 and edge <= vah): continue
            if (d > 0 and Cc[i] < l886) or (d < 0 and Cc[i] > l886): dead = True
            if dead or trades >= 2 or losses >= 2: break
            if g.index[i] < busy_until: continue
            inzone = (Ll[i] <= l705) if d > 0 else (Hh[i] >= l705)
            if inzone: touched = True
            bull = Cc[i] > O[i] if d > 0 else Cc[i] < O[i]
            rngb = Hh[i] - Ll[i]
            wk = ((min(O[i], Cc[i]) - Ll[i]) if d > 0 else (Hh[i] - max(O[i], Cc[i]))) / rngb if rngb > 0 else 0
            if A is None:
                if inzone and bull and wk >= wick and (not use_delta or D[i] * d < 0):
                    A = i
                continue
            # after A
            if (d > 0 and Ll[i] < Ll[A]) or (d < 0 and Hh[i] > Hh[A]):
                A = i if (inzone and bull and wk >= wick and (not use_delta or D[i] * d < 0)) else None; continue
            dipped = (Ll[i] < O[i]) if d > 0 else (Hh[i] > O[i])
            if dipped and bull and i - A <= 6:
                e = Cc[i]; buf = BUF if BUF else e * 0.0003
                stop = Ll[i] - buf if d > 0 else Hh[i] + buf
                risk = abs(e - stop)
                side = rng.choice([-1, 1]) if rand else d
                if tgt_mode == "swing":
                    R = abs(ext - e) / risk
                    if R < 1.0: A = None; continue
                else:
                    R = float(tgt_mode[:-1])
                stp = e - side * risk; tgt = e + side * R * risk
                tent = g.index[i] + pd.Timedelta("5min")
                px, tx = exit_trade(tent, side, e, stp, tgt, pd.Timestamp(day).tz_localize("America/New_York") + pd.Timedelta("16h"))
                pts = side * (px - e) - COST(e)
                out.append((g.index[i], side, risk, pts / risk, pts / e * 100))
                trades += 1; losses += pts < 0; busy_until = tx; A = None
    return pd.DataFrame(out, columns=["t", "side", "risk", "R", "pct"])


def s(tr, lab):
    if len(tr) == 0: return dict(label=lab, n=0)
    pf = lambda x: round(x.R[x.R > 0].sum() / max(1e-9, -x.R[x.R < 0].sum()), 2) if len(x) else np.nan
    y = tr.t.dt.year
    return dict(label=lab, n=len(tr), win=round((tr.R > 0).mean() * 100, 1), pf=pf(tr), avgR=round(tr.R.mean(), 3),
                sumR=round(tr.R.sum(), 1), dev=pf(tr[y <= 2023]), hold=pf(tr[y >= 2024]))


if __name__ == "__main__":
    rows = []
    for tm in ["1.5R", "2R", "swing"]:
        rows.append(s(run(tm), f"{tm} strict VA"))
    rows.append(s(run("1.5R", strict_va=False), "1.5R loose VA"))
    rows.append(s(run("1.5R", use_va=False), "1.5R no VA filter"))
    rows.append(s(run("1.5R", wick=0.4), "1.5R + wick>=40%"))
    if MODE == "btc":
        rows.append(s(run("1.5R", use_delta=True), "1.5R + delta<0 absorption"))
        rows.append(s(run("1.5R", use_delta=True, use_va=False), "1.5R + delta, no VA"))
        rows.append(s(run("2R", use_delta=True, use_va=False), "2R + delta, no VA"))
        rows.append(s(run("1.5R", use_delta=True, use_va=False, wick=0.4), "1.5R + delta + wick, no VA"))
    for lab, kw in [("RANDOM 1.5R strict", dict(tgt_mode="1.5R")), ("RANDOM 1.5R no VA", dict(tgt_mode="1.5R", use_va=False))] + ([("RANDOM delta no VA", dict(tgt_mode="1.5R", use_va=False, use_delta=True)), ("RANDOM delta strict", dict(tgt_mode="1.5R", use_delta=True))] if MODE == "btc" else []):
        pfs = [s(run(rand=True, seed=k, **kw), "")["pf"] for k in range(10)]
        rows.append(dict(label=f"{lab}: mean {np.mean(pfs):.2f} [{min(pfs)}-{max(pfs)}]"))
    print(pd.DataFrame(rows).to_string(index=False))
    b = run("1.5R", use_va=False, use_delta=(MODE == "btc")); b["y"] = b.t.dt.year
    print(b.groupby("y").apply(lambda x: f"n={len(x)} win={(x.R>0).mean()*100:.0f}% pf={x.R[x.R>0].sum()/-x.R[x.R<0].sum():.2f}").to_dict())
