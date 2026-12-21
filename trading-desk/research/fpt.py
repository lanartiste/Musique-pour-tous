"""Fair Pricing Theory (JJ Simon) backtest on Nasdaq-100 1m bars (NY time).

Rules taken from the video (1m chart, NQ, first 90 min of each session):
  FP  = session open price (9:30 NY).  On 8:30 news days: FP = pre-news price
        (open of the 8:30 bar), and the NY window starts at 8:31.
  T1  continuation: colour of the opening candle, entered on the first bar in the
        first 5 minutes that closes beyond the extreme of the 3 previous bars in that
        colour's direction.  Optional HTF bias = invert the last 6-12h move.
        SL 25 / TP 38; if the opening candle range > 25 -> SL 50 / TP 76.
  REV reversion toward FP, entry at bar close:
        displacement: prev candle opposite colour, body > prev body, close beyond prev wick
        break of structure: close beyond the latest unbroken 3-bar fractal swing
        need distance-to-FP >= 0.8 * TP  (his 80% rule)
        eval mode: SL 25 / TP 38 static.  funded mode: TP = FP (distance), SL 25.
        3 consecutive losses in a session -> stop.
  Same-bar SL+TP -> SL.  Cost in points per round trip.
"""
import numpy as np, pandas as pd, sys

df = pd.read_pickle("nq1m.pkl")
t = df.t
O, H, L, C = (df[k].to_numpy() for k in "ohlc")
mins = (t.dt.hour * 60 + t.dt.minute).to_numpy()
dates = t.dt.date.to_numpy()
N = len(df)

# index of each (date, minute)
key = pd.Series(np.arange(N), index=pd.MultiIndex.from_arrays([dates, mins]))
kd = key.to_dict()
udays = sorted(set(dates))


def resolve(i, side, sl, tp, cost, last):
    """entry at close of bar i. returns (R in points, exit index)"""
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


def news_day(d):
    i = kd.get((d, 510))  # 8:30
    if i is None: return False
    pre = [kd.get((d, m)) for m in range(480, 510)]
    pre = [k for k in pre if k is not None]
    if len(pre) < 20: return False
    med = np.median(H[pre] - L[pre])
    return (H[i] - L[i]) > 4 * med and (H[i] - L[i]) > 15


def run(sess_open=570, win=90, news=True, htf=True, mode="eval", cost=1.0,
        do_cont=True, do_rev=True, entries=("disp", "bos"), scale=1.0, sl_f=25.0,
        maxloss=3, random_dir=False, seed=0):
    rng = np.random.default_rng(seed)
    SL, TP = 25.0 * scale * sl_f / 25.0, 38.0 * scale
    trades = []
    for d in udays:
        i0 = kd.get((d, sess_open))
        if i0 is None: continue
        start, fp = i0, O[i0]
        isnews = False
        if news and sess_open == 570 and news_day(d):
            ip = kd[(d, 510)]
            start, fp, isnews = ip + 1, O[ip], True
        # last bar of the window and forced exit (session close 16:00 for NY, +4h otherwise)
        end_m = sess_open + win
        iend = None
        for m in range(end_m, end_m - 10, -1):
            iend = kd.get((d, m))
            if iend is not None: break
        if iend is None: continue
        ilast = iend + 240
        # ---------------- T1 continuation
        if do_cont:
            col = np.sign(C[i0] - O[i0])
            ok = col != 0
            if htf and ok:
                back = kd.get((d, sess_open - 1))
                ref = i0 - 9 * 60  # ~9h back (middle of 6-12h)
                if back is None or ref < 0: ok = False
                else:
                    mv = C[back] - C[ref]
                    ok = np.sign(mv) == -col  # invert the previous 6-12h move
            if ok:
                big = (H[i0] - L[i0]) > 25 * scale
                sl, tp = (2 * SL, 2 * TP) if big else (SL, TP)
                for i in range(i0, i0 + 5):
                    if i < 3: continue
                    if col > 0 and C[i] > H[i - 3:i].max() and C[i] > O[i]:
                        side = 1
                    elif col < 0 and C[i] < L[i - 3:i].min() and C[i] < O[i]:
                        side = -1
                    else:
                        continue
                    if random_dir: side = rng.choice([-1, 1])
                    r, j = resolve(i, side, sl, tp, cost, ilast)
                    trades.append((d, "cont", isnews, side, r / sl, r, i, j))
                    break
        # ---------------- reversions
        if not do_rev: continue
        swing_lo = swing_hi = None
        streak, open_until = 0, -1
        pend = []  # (exit_idx, win)
        for i in range(max(start, 2), iend + 1):
            # update fractals confirmed at bar i (pivot at i-1)
            if L[i - 1] < L[i - 2] and L[i - 1] < L[i]: swing_lo = L[i - 1]
            if H[i - 1] > H[i - 2] and H[i - 1] > H[i]: swing_hi = H[i - 1]
            # resolve the loss streak by exit order
            for p in sorted([p for p in pend if p[0] <= i]):
                streak = 0 if p[1] else streak + 1
            pend = [p for p in pend if p[0] > i]
            if streak >= maxloss: break
            if isnews and i < start: continue
            dist = C[i] - fp
            side = -1 if dist > 0 else 1
            sig = None
            pc, po = C[i - 1], O[i - 1]
            if side < 0:
                if "disp" in entries and pc > po and C[i] < O[i] and (O[i] - C[i]) > (pc - po) and C[i] < L[i - 1]:
                    sig = "disp"
                if "bos" in entries and swing_lo is not None and C[i] < swing_lo and C[i - 1] >= swing_lo:
                    sig = sig or "bos"
            else:
                if "disp" in entries and pc < po and C[i] > O[i] and (C[i] - O[i]) > (po - pc) and C[i] > H[i - 1]:
                    sig = "disp"
                if "bos" in entries and swing_hi is not None and C[i] > swing_hi and C[i - 1] <= swing_hi:
                    sig = sig or "bos"
            if sig is None: continue
            if sig == "bos":
                if side < 0: swing_lo = None
                else: swing_hi = None
            ad = abs(dist)
            if mode == "eval":
                sl, tp = SL, TP
            else:
                sl, tp = SL, ad
            if ad < 0.8 * tp or ad < 0.8 * TP: continue
            sd = rng.choice([-1, 1]) if random_dir else side
            r, j = resolve(i, sd, sl, tp, cost, ilast)
            trades.append((d, sig, isnews, sd, r / sl, r, i, j))
            pend.append((j, r > 0))
    return pd.DataFrame(trades, columns=["date", "kind", "news", "side", "R", "pts", "i", "j"])


def summ(tr, label=""):
    if len(tr) == 0: return dict(label=label, n=0)
    w = tr.pts[tr.pts > 0].sum(); l = -tr.pts[tr.pts < 0].sum()
    yr = pd.to_datetime(tr.date).dt.year
    dev = tr[yr <= 2023]; hold = tr[yr >= 2024]
    pf = lambda x: round(x.pts[x.pts > 0].sum() / max(1e-9, -x.pts[x.pts < 0].sum()), 2)
    return dict(label=label, n=len(tr), win=round((tr.pts > 0).mean() * 100, 1),
                pf=round(w / max(l, 1e-9), 2), avgR=round(tr.R.mean(), 3),
                pts_total=round(tr.pts.sum()), dev_pf=pf(dev), hold_pf=pf(hold),
                per_day=round(len(tr) / tr.date.nunique(), 2))


if __name__ == "__main__":
    rows = []
    for cost in (0.0, 1.0):
        base = run(cost=cost)
        rows.append(summ(base, f"NY eval all c={cost}"))
        for k in ("cont", "disp", "bos"):
            rows.append(summ(base[base.kind == k], f"  {k} c={cost}"))
        rows.append(summ(base[base.news], f"  news-days c={cost}"))
        rows.append(summ(base[~base.news], f"  normal-days c={cost}"))
        rows.append(summ(run(cost=cost, htf=False, do_rev=False), f"NY cont no-HTF c={cost}"))
        rows.append(summ(run(cost=cost, news=False), f"NY eval no-news-logic c={cost}"))
        rows.append(summ(run(cost=cost, mode="funded"), f"NY funded TP=FP c={cost}"))
        rows.append(summ(run(cost=cost, mode="funded", sl_f=50), f"NY funded TP=FP SL50 c={cost}"))
        rows.append(summ(run(cost=cost, random_dir=True), f"RANDOM dir same times c={cost}"))
    print(pd.DataFrame(rows).to_string(index=False))
