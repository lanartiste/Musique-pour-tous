import pandas as pd, numpy as np, zipfile, glob, sys, os
from multiprocessing import Pool
def one(z):
    try:
        with zipfile.ZipFile(z) as f:
            df=pd.read_csv(f.open(f.namelist()[0]),usecols=[1,2,5,6])
    except Exception as e:
        return None
    df.columns=["p","q","t","bm"]
    if df.t.iloc[0] > 1e14: df["t"]//=1000
    df["m"]=df.t//60000
    df["bm"]=df.bm.astype(str).str.lower().eq("true")
    sell=df.bm  # buyer is maker -> aggressive seller
    df["sv"]=np.where(sell,df.q,0.0); df["bv"]=np.where(sell,0.0,df.q)
    g=df.groupby("m")
    b=pd.DataFrame({"o":g.p.first(),"h":g.p.max(),"l":g.p.min(),"c":g.p.last(),"bv":g.bv.sum(),"sv":g.sv.sum()})
    # aggressive volume printed in the bottom / top band of each bar (absorption at the extreme)
    df=df.join(b[["h","l"]],on="m")
    band=df.p*0.0002
    df["sv_low"]=np.where(df.p<=df.l+band,df.sv,0.0)
    df["bv_high"]=np.where(df.p>=df.h-band,df.bv,0.0)
    g=df.groupby("m"); b["sv_low"]=g.sv_low.sum(); b["bv_high"]=g.bv_high.sum()
    # volume per $10 price bin for the session profile
    return b
if __name__=="__main__":
    zs=sorted(glob.glob("zips/*.zip"))
    with Pool(4) as p: res=p.map(one,zs)
    bad=[z for z,r in zip(zs,res) if r is None]; print("bad",bad)
    b=pd.concat([r for r in res if r is not None]).sort_index()
    b.index=pd.to_datetime(b.index*60000,unit="ms",utc=True)
    b.to_pickle("btc_of_1m.pkl"); print(b.shape, b.index[0], b.index[-1]); print(b.head())
