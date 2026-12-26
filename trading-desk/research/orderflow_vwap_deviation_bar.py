import sys; F=sys.argv[1]; sys.argv=['x',F]
exec(open('vwapsweep.py').read().split('if __name__')[0])
D5=(x.bv-x.sv).to_numpy(); VA=pd.Series(V).rolling(20).mean().shift(1).to_numpy()
def sig2(K=1.6, band=True, need_delta=True, need_eng=True):
    out=[]; n=5; ph=pl=None; sL=sH=None
    for i in range(2*n+1,N):
        if day[i]!=day[i-1]: ph=pl=sL=sH=None
        j=i-n
        if day[j]==day[i] and j-n>=day_start[day[i]]:
            if H[j]==H[j-n:j+n+1].max(): ph=H[j]
            if L[j]==L[j-n:j+n+1].min(): pl=L[j]
        if pl is not None and L[i]<pl:
            if not band or L[i]<=VW[i]-2*SD[i]: sL=(i,L[i])
            pl=None
        if ph is not None and H[i]>ph:
            if not band or H[i]>=VW[i]+2*SD[i]: sH=(i,H[i])
            ph=None
        vol_ok = V[i]>=K*VA[i]
        if sL and i-sL[0]<=3:
            eng=C[i]>O[i] and O[i-1]>C[i-1] and C[i]>=O[i-1] and O[i]<=C[i-1]
            if (eng or not need_eng and C[i]>O[i]) and vol_ok and (D5[i]>0 or not need_delta) and C[i]<VW[i]:
                out.append((i,1,min(sL[1],L[sL[0]:i+1].min()))); sL=None
        if sH and i-sH[0]<=3:
            eng=C[i]<O[i] and O[i-1]<C[i-1] and C[i]<=O[i-1] and O[i]>=C[i-1]
            if (eng or not need_eng and C[i]<O[i]) and vol_ok and (D5[i]<0 or not need_delta) and C[i]>VW[i]:
                out.append((i,-1,max(sH[1],H[sH[0]:i+1].max()))); sH=None
    return out
rows=[]; mid=T[0]+(T[-1]-T[0])/2
for lab,kw in [('band+sweep+engulf+vol1.6+delta',{}),('same, no delta',dict(need_delta=False)),('vol x1.2',dict(K=1.2)),('any reversal bar',dict(need_eng=False)),('no band',dict(band=False))]:
    s=sig2(**kw)
    for tg in ('vwap','2R'):
        r=run(s,target=tg); rnd=[pf(run(s,target=tg,rand=True,seed=q).R) for q in range(30)]
        rows.append(dict(rule=lab,target=tg,n=len(r),win=round((r.R>0).mean()*100,1) if len(r) else 0,pf=pf(r.R),
            h1=pf(r.R[r.t<mid]),h2=pf(r.R[r.t>=mid]),rand_mean=round(np.nanmean(rnd),2),rand_p95=round(np.nanpercentile(rnd,95),2)))
pd.set_option('display.float_format',lambda v:f'{v:.2f}' if abs(v)<1e3 else 'inf')
print(F,T[0].date(),'->',T[-1].date()); print(pd.DataFrame(rows).to_string(index=False))
