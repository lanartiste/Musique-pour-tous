import sys; TF=sys.argv[1]; sys.argv=['x','xauusdt_1m.pkl',TF]
exec(open('goldof.py').read().split('if __name__')[0])
rows=[]
for w,th in [(12,1.0),(20,1.5),(30,1.5)]:
    a=pd.Series(C>VW).groupby(day).transform(lambda s: s.rolling(w).sum()).to_numpy()
    sig=[]
    for i in range(101,N-1):
        if a[i]>=w and L[i]<=VW[i] and C[i]>VW[i] and C[i]>O[i] and dz[i]>th: sig.append((i,1,L[i]))
        elif a[i]==0 and H[i]>=VW[i] and C[i]<VW[i] and C[i]<O[i] and dz[i]<-th: sig.append((i,-1,H[i]))
    SIG['OF5']=sig; r=run('OF5')
    p=[pf(run('OF5',rand=True,seed=s).R) for s in range(50)]
    d=st(r,f'{TF} w={w} dz>{th}'); d['rand_mean']=round(np.mean(p),2); d['rand_p95']=round(np.percentile(p,95),2)
    d['longs']=sum(1 for s in sig if s[1]>0); rows.append(d)
print(pd.DataFrame(rows).to_string(index=False))
