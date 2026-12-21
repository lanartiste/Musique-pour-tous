"""Absorption / trapped-traders model (Kenneth Baggett video) tested on BTCUSDT perp tick data (aggressor side known).
Long: bar A = heavy aggressive selling (sv >= k x median 60) printed at the bar low (sv_low/sv >= share), delta<0,
      but price held (close in upper part of the bar). Within 3 bars, no new low and a bar with positive delta and
      green body -> enter at its close. Stop below A low. Target rr x risk. Max hold 60 bars. Short = mirror.
Location variant: A extreme within `near` of the developing session POC (UTC day, $-bins of 0.03%)."""
import pandas as pd, numpy as np, sys
b=pd.read_pickle("btc_of_1m.pkl")
O,H,L,C,BV,SV,SVL,BVH=(b[k].to_numpy() for k in ["o","h","l","c","bv","sv","sv_low","bv_high"])
N=len(b); D=BV-SV; days=b.index.date
medS=pd.Series(SV).rolling(60).median().to_numpy(); medB=pd.Series(BV).rolling(60).median().to_numpy()
# developing POC
poc=np.full(N,np.nan); cur=None; prof={}
for i in range(N):
    if days[i]!=cur: cur=days[i]; prof={}
    w=C[i]*0.0003; k=int(((H[i]+L[i]+C[i])/3)//w)
    prof[k]=prof.get(k,0)+BV[i]+SV[i]; kk=max(prof,key=prof.get); poc[i]=(kk+0.5)*w
def run(k=2.0,share=0.3,hold=0.4,rr=2.3,near=None,cost=0.0,rand=False,seed=0,maxhold=60):
    rng=np.random.default_rng(seed); out=[]; busy=-1
    for i in range(62,N-1):
        if i<=busy: continue
        sig=0
        for a in range(i-3,i):
            rgA=H[a]-L[a]
            if rgA<=0: continue
            # long setup
            if (SV[a]>=k*medS[a] and SVL[a]>=share*SV[a] and D[a]<0 and C[a]>=L[a]+hold*rgA
                and L[a+1:i+1].min()>=L[a] and D[i]>0 and C[i]>O[i]
                and (near is None or abs(L[a]-poc[a])<=near*C[a])):
                sig=1; ext=L[a]; break
            if (BV[a]>=k*medB[a] and BVH[a]>=share*BV[a] and D[a]>0 and C[a]<=H[a]-hold*rgA
                and H[a+1:i+1].max()<=H[a] and D[i]<0 and C[i]<O[i]
                and (near is None or abs(H[a]-poc[a])<=near*C[a])):
                sig=-1; ext=H[a]; break
        if not sig: continue
        e=C[i]; sl=abs(e-ext)+e*0.0001
        if sl<=0: continue
        side=rng.choice([-1,1]) if rand else sig
        tp=rr*sl; r=None
        for j in range(i+1,min(i+1+maxhold,N)):
            if side>0:
                if L[j]<=e-sl: r=-sl; break
                if H[j]>=e+tp: r=tp; break
            else:
                if H[j]>=e+sl: r=-sl; break
                if L[j]<=e-tp: r=tp; break
        if r is None: r=side*(C[j]-e)
        r-=cost*e
        out.append((b.index[i],side,sl/e*100,r/sl)); busy=j
    return pd.DataFrame(out,columns=["t","side","sl_pct","R"])
def s(tr,lab):
    if len(tr)==0: return dict(label=lab,n=0)
    w=tr.R[tr.R>0].sum(); l=-tr.R[tr.R<0].sum(); m=tr.t.dt.month
    pf=lambda x: round(x.R[x.R>0].sum()/max(1e-9,-x.R[x.R<0].sum()),2)
    return dict(label=lab,n=len(tr),win=round((tr.R>0).mean()*100,1),pf=round(w/l,2),avgR=round(tr.R.mean(),3),
                sl_pct=round(tr.sl_pct.mean(),3),pf_JunAug=pf(tr[m<=8]),pf_SepDec=pf(tr[m>=9]))
if __name__=="__main__":
    rows=[]
    for cost in (0.0,0.0001,0.0004):
        rows.append(s(run(cost=cost),f"base c={cost*100:.2f}%"))
        rows.append(s(run(cost=cost,near=0.001),f"near POC c={cost*100:.2f}%"))
        rows.append(s(run(cost=cost,rand=True),f"RANDOM c={cost*100:.2f}%"))
    for k in (1.5,3.0):
        for rr in (1.0,2.3):
            rows.append(s(run(k=k,rr=rr,cost=0.0001),f"k={k} rr={rr} c=0.01%"))
    rows.append(s(run(share=0.5,hold=0.6,cost=0.0001),"strict absorption c=0.01%"))
    print(pd.DataFrame(rows).to_string(index=False))
    rs=[s(run(cost=0.0001,rand=True,seed=x),"")["pf"] for x in range(10)]
    print("random 10 seeds (c=0.01%):",rs,"mean",np.mean(rs))
