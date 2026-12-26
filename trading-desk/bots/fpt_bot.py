"""Fair Pricing Theory bot: bar-by-bar engine (1m, NY time) + paper broker.

Same rules as research/fpt.py and fair_pricing_theory.pine (NY 9:30 session, eval mode).
It does NOT send real orders. `PaperBroker` simulates fills; to go live, replace it
with a broker adapter that implements `place(side, entry, sl, tp)` and `on_bar(bar)`.

Usage:
  python3 fpt_bot.py replay nq1m.pkl 2025      # replay one year, print stats
Feed live bars by calling engine.on_bar(t, o, h, l, c) once per closed 1m bar.
"""
from dataclasses import dataclass, field
import sys
import numpy as np


@dataclass
class Params:
    open_min: int = 9 * 60 + 30
    window: int = 90
    sl: float = 25.0
    tp: float = 38.0
    need80: float = 0.8
    max_losses: int = 3
    news: bool = True
    news_mult: float = 4.0
    htf: bool = True
    cost: float = 1.0          # points per round trip (paper)


@dataclass
class Position:
    side: int
    entry: float
    sl: float
    tp: float
    kind: str
    t_in: object


class PaperBroker:
    def __init__(self, cost):
        self.pos, self.closed, self.cost = None, [], cost

    def place(self, side, entry, sl, tp, kind, t):
        if self.pos is None:
            self.pos = Position(side, entry, sl, tp, kind, t)

    def on_bar(self, t, o, h, l, c):
        """returns realised points if the position closed on this bar"""
        p = self.pos
        if p is None: return None
        if p.side > 0:
            hit_sl, hit_tp = l <= p.entry - p.sl, h >= p.entry + p.tp
        else:
            hit_sl, hit_tp = h >= p.entry + p.sl, l <= p.entry - p.tp
        if hit_sl or hit_tp:
            pts = (-p.sl if hit_sl else p.tp) - self.cost   # same bar: stop first
            self.closed.append((p.t_in, t, p.kind, p.side, pts))
            self.pos = None
            return pts
        return None


@dataclass
class Engine:
    prm: Params
    broker: PaperBroker
    bars: list = field(default_factory=list)   # (t, o, h, l, c) rolling history
    fp: float = None
    news_day: bool = False
    news_fp: float = None
    swing_lo: float = None
    swing_hi: float = None
    streak: int = 0
    cont_dir: int = 0
    cont_done: bool = True
    open_rng: float = 0.0

    def on_bar(self, t, o, h, l, c):
        P, B = self.prm, self.bars
        B.append((t, o, h, l, c))
        if len(B) > 600: del B[0]
        res = self.broker.on_bar(t, o, h, l, c)
        if res is not None:
            self.streak = 0 if res > 0 else self.streak + 1
        tm = t.hour * 60 + t.minute
        if len(B) < 40: return
        # ---- news detection at 8:30
        if tm == 510:
            med = np.median([b[2] - b[3] for b in B[-31:-1]])
            self.news_day = P.news and (h - l) > P.news_mult * med and (h - l) > 15
            self.news_fp = o
            if self.news_day:
                self.fp, self.streak = o, 0
        if tm == P.open_min:
            if not self.news_day:
                self.fp, self.streak = o, 0
            col = int(np.sign(c - o))
            mv = B[-2][4] - B[-541][4] if len(B) > 541 else 0
            self.cont_dir = col if (not P.htf or np.sign(mv) == -col) else 0
            self.cont_done, self.open_rng = False, h - l
        news_win = self.news_day and 510 < tm < P.open_min
        in_win = P.open_min <= tm < P.open_min + P.window
        if tm == 0: self.news_day, self.fp = False, None
        # ---- fractals (pivot at previous bar)
        (_, o1, h1, l1, c1), (_, _, h2, l2, _) = B[-2][:5], B[-3][:5]
        if l1 < l2 and l1 < l: self.swing_lo = l1
        if h1 > h2 and h1 > h: self.swing_hi = h1
        if not (in_win or news_win) or self.fp is None: return
        flat = self.broker.pos is None
        # ---- continuation, first 5 minutes
        if in_win and tm < P.open_min + 5 and not self.cont_done and self.cont_dir and flat:
            hh = max(b[2] for b in B[-4:-1]); ll = min(b[3] for b in B[-4:-1])
            side = 0
            if self.cont_dir > 0 and c > hh and c > o: side = 1
            if self.cont_dir < 0 and c < ll and c < o: side = -1
            if side:
                big = self.open_rng > P.sl
                k = 2 if big else 1
                self.broker.place(side, c, k * P.sl, k * P.tp, "cont", t)
                self.cont_done = True
                return
        # ---- reversions toward FP
        if self.streak >= P.max_losses: return
        dist = c - self.fp
        side = -1 if dist > 0 else 1
        sig = None
        if side < 0:
            if c1 > o1 and c < o and (o - c) > (c1 - o1) and c < l1: sig = "disp"
            if self.swing_lo is not None and c < self.swing_lo <= c1: sig = sig or "bos"
        else:
            if c1 < o1 and c > o and (c - o) > (o1 - c1) and c > h1: sig = "disp"
            if self.swing_hi is not None and c > self.swing_hi >= c1: sig = sig or "bos"
        if sig == "bos":
            if side < 0: self.swing_lo = None
            else: self.swing_hi = None
        if sig and flat and abs(dist) >= P.need80 * P.tp:
            self.broker.place(side, c, P.sl, P.tp, sig, t)


def replay(path, year):
    import pandas as pd
    df = pd.read_pickle(path)
    df = df[df.t.dt.year == int(year)]
    prm = Params()
    eng = Engine(prm, PaperBroker(prm.cost))
    for r in df.itertuples():
        eng.on_bar(r.t, r.o, r.h, r.l, r.c)
    tr = pd.DataFrame(eng.broker.closed, columns=["t_in", "t_out", "kind", "side", "pts"])
    w, ls = tr.pts[tr.pts > 0].sum(), -tr.pts[tr.pts < 0].sum()
    print(f"{year}: trades {len(tr)}  win {100*(tr.pts>0).mean():.1f}%  PF {w/max(ls,1e-9):.2f}  pts {tr.pts.sum():.0f}")
    print(tr.groupby("kind").pts.agg(["count", "sum"]))
    return tr


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "replay":
        replay(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
