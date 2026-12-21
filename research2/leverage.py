"""QLD/TQQQ held only while QQQ > 200-day SMA, else T-bills. Leverage simulated from daily index returns.
Signal at close of day t, trade at close of day t+1 (one full day of lag). Cash earns 13-week T-bill (^IRX).
Simulated leveraged daily return = L*r - (L-1)*(rf+SPREAD) - ER/252.  SPREAD is the swap financing premium over T-bills, calibrated below."""
import sys, json, pandas as pd, numpy as np
sys.path.insert(0,'research2'); from common import A, rf_daily, stats, table
ER={1:0.0020,2:0.0095,3:0.0086}  # QQQ 0.20%, QLD 0.95%, TQQQ 0.86% (current, older were 0.95%)
SW=0.10/100  # 10 bp per switch (spread + slippage)
def letf(r,rf,L,spread): return L*r-(L-1)*(rf+spread/252)-ER[L]/252 if L>1 else r-0*rf
out={}
# ---- calibration vs the real ETFs ----
q=A['QQQ'].dropna(); rq=q.pct_change().dropna(); rf=rf_daily(rq.index)
cal={}
for t,L in [('QLD',2),('TQQQ',3)]:
    real=A[t].dropna().pct_change().dropna(); idx=real.index.intersection(rq.index)
    for sp in [0.0,0.005,0.01]:
        sim=letf(rq[idx],rf[idx],L,sp)
        cal[f"{t} spread {sp*100:.1f}%"]=dict(real_CAGR=stats(real[idx],rf)['CAGR'],sim_CAGR=stats(sim,rf)['CAGR'],corr=round(float(np.corrcoef(real[idx],sim)[0,1]),4),start=str(idx[0].date()))
print(json.dumps(cal,indent=1)); out['calibration']=cal
SPREAD=float(sys.argv[1]) if len(sys.argv)>1 else 0.005
def run(px, r, rf, n=200, L=3, filt=True, band=0.0):
    sma=px.rolling(n).mean()
    if band==0: sig=(px>sma).astype(float)
    else:
        s=[];cur=0.0
        for p,m in zip(px.values,sma.values):
            if np.isnan(m): s.append(0.0); continue
            if cur==0 and p>m*(1+band): cur=1.0
            elif cur==1 and p<m*(1-band): cur=0.0
            s.append(cur)
        sig=pd.Series(s,px.index)
    if not filt: sig=pd.Series(1.0,px.index)
    pos=sig.shift(2).reindex(r.index).fillna(0)   # known at close t, traded at close t+1, earns from t+2
    lr=letf(r,rf,L,SPREAD)
    ret=pos*lr+(1-pos)*rf - SW*pos.diff().abs().fillna(0)
    sw=pos.diff().abs().sum()/(len(r)/252)
    return ret, sw, pos.mean()
def block(px,r,label,start):
    px=px[px.index>=pd.Timestamp(start)-pd.Timedelta(days=400)]
    r=r[r.index>=start]; rf=rf_daily(r.index); rows=[]; meta={}
    for name,L,f in [("QQQ buy & hold",1,False),("QQQ + 200d filter",1,True),("QLD buy & hold (sim)",2,False),("QLD + 200d filter",2,True),("TQQQ buy & hold (sim)",3,False),("TQQQ + 200d filter",3,True)]:
        ret,sw,inm=run(px,r,rf,200,L,f); s=stats(ret,rf); rows.append((name,s)); meta[name]=dict(switches_per_yr=round(sw,1),in_market=round(inm,2),**s)
    print(f"\n### {label}\n"); print(table(rows)); return meta,rows
# underlying for long history: ^NDX price index (no dividends) 1985+, QQQ adjusted 1999+
ndx=A['^NDX'].dropna(); rn=ndx.pct_change().dropna()
out['ndx_1986']=block(ndx,rn,"Nasdaq-100 price index, 1986 to now (no dividends)","1986-01-01")[0]
out['qqq_1999']=block(q,rq,"QQQ, 2000 to now","2000-01-01")[0]
out['qqq_2010']=block(q,rq,"QQQ, Feb 2010 to now (TQQQ era, the period people quote)","2010-02-11")[0]
out['qqq_2014']=block(q,rq,"QQQ, Sep 2014 to now (same window as the 80/20 BTC test)","2014-09-17")[0]
# subperiods for the headline variant
sub={}
for a,b in [("1986","1999"),("2000","2009"),("2010","2019"),("2020","2026")]:
    u,ur=(ndx,rn) if a=="1986" else (q,rq)
    r=ur[(ur.index>=a)&(ur.index<=f"{b}-12-31")]; rf=rf_daily(r.index)
    sub[f"{a}-{b}"]={n:stats(run(u,r,rf,200,L,f)[0],rf) for n,L,f in [("QQQ",1,False),("QLD+filter",2,True),("TQQQ+filter",3,True),("TQQQ hold",3,False)]}
out['subperiods']=sub
print("\n### Subperiods (CAGR / MaxDD)")
for k,v in sub.items(): print(k," | ".join(f"{n}: {s['CAGR']}% / {s['MaxDD']}%" for n,s in v.items()))
# robustness: SMA length and band, TQQQ, 2000-now
rob={}
r=rq[rq.index>="2000-01-01"]; rf=rf_daily(r.index)
for n in [50,100,150,200,250,300]:
    for band in [0.0,0.02]:
        ret,sw,_=run(q,r,rf,n,3,True,band); s=stats(ret,rf); rob[f"SMA{n} band{int(band*100)}%"]=dict(CAGR=s['CAGR'],MaxDD=s['MaxDD'],Sharpe=s['Sharpe'],switches=round(sw,1))
for L in [2,3]:
    ret,sw,_=run(q,r,rf,200,L,True,0.0)
out['robustness_tqqq_2000']=rob
print("\n### TQQQ+filter robustness 2000-now"); [print(k,v) for k,v in rob.items()]
# spread stress
st={}
for sp in [0.0,0.005,0.01,0.02]:
    SPREAD=sp; ret,_,_=run(q,r,rf,200,3,True); st[f"{sp*100:.1f}%"]=stats(ret,rf)['CAGR']
out['spread_stress_tqqq_filter_2000']=st; print("\nspread stress",st)
json.dump(out,open('research2/leverage_results.json','w'),indent=1,default=str)
