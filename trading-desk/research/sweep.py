from fpt import *
rows=[]
# other sessions (scale stops by session volatility vs NY first 90 min)
rng_ny = np.median((H-L)[(mins>=570)&(mins<660)])
for name,so in [("Asia 18:00",18*60),("Asia 20:00",20*60),("London 03:00",180),("NY PM 14:00",840)]:
    m=(mins>=so)&(mins<so+90); sc=float(np.median((H-L)[m])/rng_ny)
    for c in (0.0,1.0):
        tr=run(sess_open=so,news=False,cost=c*sc,scale=sc)
        rows.append(summ(tr,f"{name} sc={sc:.2f} c={c}"))
        rows.append(summ(run(sess_open=so,news=False,cost=c*sc,scale=sc,random_dir=True),f"  random {name} c={c}"))
# NY stop/target grid
for sl,tp in [(25,38),(37.5,57),(50,76),(25,50),(25,25),(50,50),(25,100)]:
    f=tp/38.0
    tr=run(cost=1.0,scale=f,sl_f=sl/f)
    rows.append(summ(tr,f"NY SL{sl}/TP{tp} c=1"))
for ml in (2,3,99):
    rows.append(summ(run(cost=1.0,maxloss=ml),f"NY maxloss={ml} c=1"))
print(pd.DataFrame(rows).to_string(index=False))
base=run(cost=1.0)
base["y"]=pd.to_datetime(base.date).dt.year
print(base.groupby("y").apply(lambda x: pd.Series(dict(n=len(x),win=round((x.pts>0).mean()*100,1),pf=round(x.pts[x.pts>0].sum()/-x.pts[x.pts<0].sum(),2),pts=round(x.pts.sum())))))
