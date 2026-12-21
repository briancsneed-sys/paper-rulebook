"""Side-by-side on one window (Sep 2014 - now), and how strong each edge over QQQ is (t-stat of the monthly return difference)."""
import sys, io, json, runpy, contextlib, pandas as pd, numpy as np
sys.path.insert(0,'research2'); from common import A, rf_daily, stats, table
with contextlib.redirect_stdout(io.StringIO()):
    sys.argv=['x','0.005']; LV=runpy.run_path('research2/leverage.py')
    LV['run'].__globals__['SPREAD']=0.005
    MO=runpy.run_path('research2/momentum.py'); BT=runpy.run_path('research2/btc8020.py')
q=A['QQQ'].dropna(); rq=q.pct_change().dropna()
def tstat(a,b):
    d=((1+a).resample('ME').prod()-(1+b.reindex(a.index)).resample('ME').prod()).dropna()
    return round(d.mean()/d.std()*np.sqrt(len(d)),2), round(d.mean()*12*100,1), round(d.std()*np.sqrt(12)*100,1)
out={}
for st in ['2001-01-31','2014-09-17']:
    r=rq[rq.index>st]; rf=rf_daily(r.index); S={'QQQ buy & hold':r}
    S['QLD + 200d filter']=LV['run'](q,r,rf,200,2,True)[0]; S['TQQQ + 200d filter']=LV['run'](q,r,rf,200,3,True)[0]
    S['TQQQ buy & hold (sim)']=LV['run'](q,r,rf,200,3,False)[0]
    for N,look,lab in [(5,126,'6-month'),(5,252,'12-month'),(10,126,'6-month'),(10,252,'12-month')]:
        S[f'Momentum top {N}, {lab}']=MO['run'](N,look,0,0.001,start=st[:7])[0]
    if st>'2014': S['80/20 QQQ/BTC (live rules)']=BT['r']
    rows=[]
    for n,x in S.items():
        x=x[x.index>st]; s=stats(x,rf)
        if n!='QQQ buy & hold': s['t_vs_QQQ'],s['excess_pa'],s['tracking_err']=tstat(x,r)
        rows.append((n,s))
    print(f"\n### From {st}\n"); print(table(rows,("CAGR","MaxDD","Sharpe","Worst","Underwater_yrs","excess_pa","tracking_err","t_vs_QQQ")))
    out[st]={n:s for n,s in rows}
json.dump(out,open('research2/compare_results.json','w'),indent=1,default=str)
