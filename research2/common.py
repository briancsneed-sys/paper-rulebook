import pandas as pd, numpy as np
A=pd.read_pickle('/tmp/d2/adj.pkl').sort_index()
def rf_daily(idx):
    irx=A['^IRX'].reindex(idx).ffill().fillna(0)/100
    return irx/252
def stats(r,rf):
    r=r.dropna(); rf=rf.reindex(r.index).fillna(0)
    eq=(1+r).cumprod(); yrs=len(r)/252
    yr=(1+r).groupby(r.index.year).prod()-1
    full=yr[[ (r.index.year==y).sum()>200 for y in yr.index]]
    ex=r-rf
    dd=eq/eq.cummax()-1
    # longest time under water, in years
    uw=(dd<0).astype(int); grp=(uw.diff()!=0).cumsum(); lw=uw.groupby(grp).sum().max()/252
    return dict(CAGR=round(100*(eq.iloc[-1]**(1/yrs)-1),1), MaxDD=round(100*dd.min(),1),
                Sharpe=round(ex.mean()/r.std()*np.sqrt(252),2), Worst=f"{100*full.min():.0f}% ({full.idxmin()})",
                Best=f"{100*full.max():.0f}% ({full.idxmax()})", Underwater_yrs=round(lw,1),
                Growth_of_10k=int(10000*eq.iloc[-1]))
def table(rows,cols=("CAGR","MaxDD","Sharpe","Worst","Best","Underwater_yrs","Growth_of_10k")):
    out="| Strategy | "+" | ".join(cols)+" |\n|"+"---|"*(len(cols)+1)+"\n"
    for n,s in rows: out+=f"| {n} | "+" | ".join(str(s.get(c,"")) for c in cols)+" |\n"
    return out
