from fpt import *
def seq(tr):
    tr=tr.sort_values("i"); out=[]; last=-1
    for r in tr.itertuples():
        if r.i>last: out.append(r); last=r.j
    return pd.DataFrame(out)
def evalsim(tr, target=3000, dd=2000, ppt=20, consist=0.5):
    tr=seq(tr); tr["d"]=pd.to_datetime(tr.date)
    days=sorted(tr.d.unique()); res=[]
    byday={d:g.pts.to_numpy()*ppt for d,g in tr.groupby("d")}
    for s in range(0,len(days)-60,3):   # a new eval every 3 trading days
        bal=0; peak=0; floor=-dd; daily=[]; out=None
        for d in days[s:s+120]:
            dp=0
            for p in byday[d]:
                bal+=p; dp+=p
                if bal<=floor: out="bust"; break
            daily.append(dp)
            if out: break
            peak=max(peak,bal); floor=min(max(floor,peak-dd),100)
            if bal>=target and max(daily)<=consist*bal: out="pass"; break
        res.append(out or "timeout")
    r=pd.Series(res).value_counts(normalize=True)
    return {k:round(v*100,1) for k,v in r.items()}, len(res)
for lab,kw in [("FPT eval 25/38",{}),("RANDOM 25/38",dict(random_dir=True)),("FPT 50/76 half size",dict(scale=2.0)),("RANDOM 50/76",dict(scale=2.0,random_dir=True))]:
    tr=run(cost=1.0*(2 if "50" in lab else 1)/ (2 if "50" in lab else 1),**kw)
    ppt=10 if "50/76" in lab else 20
    print(lab, evalsim(tr,ppt=ppt))
# random seeds spread
ps=[]
for sd in range(10):
    r,_=evalsim(run(cost=1.0,random_dir=True,seed=sd)); ps.append(r.get("pass",0))
print("random 10 seeds pass%:",ps, "mean",np.mean(ps))
