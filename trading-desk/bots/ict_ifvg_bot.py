"""ICT sweep + IFVG bot (Candice model): bar-by-bar engine on 1m bars (NY time) + paper broker.

Same rules as research/ict.py and ict_ifvg_candice.pine. It sends NO real orders:
`PaperBroker` simulates fills. A live broker adapter must implement place() and on_bar().

Usage:
  python3 ict_ifvg_bot.py replay nq1m.pkl 2025 ny        # or london
Live: call engine.on_bar(t, o, h, l, c) once per closed 1m bar (t = tz-aware NY timestamp).
"""
from dataclasses import dataclass, field
import sys


@dataclass
class Params:
    session: str = "ny"         # "ny" (09:00-11:00) or "london" (02:00-05:00)
    rr: float = 2.0
    margin: float = 1.0
    window: int = 30
    cap: float = None
    cost: float = 1.0           # points per round trip (paper)

    def __post_init__(self):
        if self.cap is None: self.cap = 25.0 if self.session == "london" else 40.0
        self.z0, self.z1 = (120, 300) if self.session == "london" else (540, 660)


class PaperBroker:
    def __init__(self, cost):
        self.pos, self.closed, self.cost = None, [], cost

    def place(self, side, entry, sl, tp, t):
        if self.pos is None: self.pos = (side, entry, sl, tp, t)

    def on_bar(self, t, o, h, l, c):
        if self.pos is None: return
        side, e, sl, tp, t0 = self.pos
        hit_sl = l <= e - sl if side > 0 else h >= e + sl
        hit_tp = h >= e + tp if side > 0 else l <= e - tp
        if hit_sl or hit_tp:
            self.closed.append((t0, t, side, sl, (-sl if hit_sl else tp) - self.cost))
            self.pos = None


@dataclass
class Engine:
    p: Params
    broker: PaperBroker
    bars: list = field(default_factory=list)
    n: int = -1
    day: dict = field(default_factory=dict)        # running Globex-day high/low
    pd_hl: tuple = None                              # previous Globex day
    asia: list = None
    lon: list = None
    post: dict = field(default_factory=dict)         # extremes made after each pool formed
    pools_hi: list = field(default_factory=list)
    pools_lo: list = field(default_factory=list)
    swept: dict = field(default_factory=lambda: {1: None, -1: None})
    done: dict = field(default_factory=lambda: {1: False, -1: False})

    @staticmethod
    def _ext(d, k, h, l):
        if k not in d: d[k] = [h, l]
        else: d[k][0] = max(d[k][0], h); d[k][1] = min(d[k][1], l)

    def on_bar(self, t, o, h, l, c):
        P = self.p
        self.n += 1
        self.bars.append((o, h, l, c))
        if len(self.bars) > 200: self.bars.pop(0)
        self.broker.on_bar(t, o, h, l, c)
        tm = t.hour * 60 + t.minute
        # ---- Globex day roll at 18:00
        if tm >= 18 * 60 and self.day.get("open_min", 0) < 18 * 60 and "hl" in self.day:
            self.pd_hl = tuple(self.day["hl"])
            self.day = {}
            self.post = {k: v for k, v in self.post.items() if k == "asia"}
            self.post["pd"] = [h, l]
        else:
            if "pd" in self.post: self._ext(self.post, "pd", h, l)
        self.day["open_min"] = tm
        self._ext(self.day, "hl", h, l)
        # ---- Asia 20:00-00:00, London 02:00-05:00
        if tm == 20 * 60: self.asia = [h, l]; self.post.pop("asia", None)
        elif tm > 20 * 60 and self.asia: self.asia = [max(self.asia[0], h), min(self.asia[1], l)]
        if tm < 18 * 60 and self.asia:
            if "asia" in self.post: self._ext(self.post, "asia", h, l)
            elif tm < 120: self.post["asia"] = [h, l]
        if tm == 120: self.lon = [h, l]
        elif 120 < tm < 300 and self.lon: self.lon = [max(self.lon[0], h), min(self.lon[1], l)]
        if tm == 300: self.post["lon"] = [h, l]
        elif tm > 300 and "lon" in self.post: self._ext(self.post, "lon", h, l)
        # ---- freeze pools at zone start (using extremes BEFORE this bar)
        if tm == P.z0:
            self.pools_hi, self.pools_lo = [], []
            cand = []
            if self.pd_hl: cand.append((self.pd_hl, "pd"))
            if self.asia: cand.append((self.asia, "asia"))
            if P.session == "ny" and self.lon: cand.append((self.lon, "lon"))
            for (ph, pl), k in cand:
                pre = self._pre.get(k)
                if pre is None or pre[0] < ph: self.pools_hi.append(ph)
                if pre is None or pre[1] > pl: self.pools_lo.append(pl)
            self.swept, self.done = {1: None, -1: None}, {1: False, -1: False}
        self._pre = {k: list(v) for k, v in self.post.items()}
        if not (P.z0 <= tm <= P.z1): return
        # ---- sweeps
        if self.swept[1] is None and self.pools_lo and l < max(self.pools_lo): self.swept[1] = self.n
        if self.swept[-1] is None and self.pools_hi and h > min(self.pools_hi): self.swept[-1] = self.n
        B = self.bars
        for side in (1, -1):
            sb = self.swept[side]
            if sb is None or self.done[side] or self.n <= sb or self.n - sb > P.window: continue
            top = None
            for back in range(1, min(len(B) - 2, self.n - (sb - 15)) + 1):
                kh, kl = B[-1 - back][1], B[-1 - back][2]
                h2, l2 = B[-3 - back][1], B[-3 - back][2]
                if side > 0 and kh < l2: top = l2; break
                if side < 0 and kl > h2: top = h2; break
            if top is None: continue
            if side > 0 and not (c > o and c > top + P.margin): continue
            if side < 0 and not (c < o and c < top - P.margin): continue
            span = B[-(self.n - sb + 1):]
            ext = min(b[2] for b in span) if side > 0 else max(b[1] for b in span)
            sl = abs(c - ext) + 1.0
            if sl > P.cap: continue
            sl = max(sl, 5.0)
            if self.broker.pos is None:
                self.broker.place(side, c, sl, P.rr * sl, t)
            self.done[side] = True

    _pre: dict = None


def replay(path, year, session):
    import pandas as pd
    df = pd.read_pickle(path)
    df = df[(df.t >= pd.Timestamp(f"{int(year)-1}-12-28", tz="America/New_York")) & (df.t.dt.year <= int(year))]
    eng = Engine(Params(session=session), PaperBroker(1.0))
    eng._pre = {}
    for r in df.itertuples():
        eng.on_bar(r.t, r.o, r.h, r.l, r.c)
    tr = pd.DataFrame(eng.broker.closed, columns=["t_in", "t_out", "side", "sl", "pts"])
    tr = tr[tr.t_in.dt.year == int(year)]
    w, ls = tr.pts[tr.pts > 0].sum(), -tr.pts[tr.pts < 0].sum()
    print(f"{session} {year}: trades {len(tr)}  win {100*(tr.pts>0).mean():.1f}%  PF {w/max(ls,1e-9):.2f}  R {(tr.pts/tr.sl).sum():.1f}")
    return tr


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "replay":
        replay(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print(__doc__)
