"""Concentrated momentum on point-in-time S&P 500 members. Equal-weight top N by trailing return, rebalanced at each month-end close.
Membership: fja05680/sp500 (members as of each month end). Prices: Yahoo adjusted closes. Names Yahoo no longer has are invisible to us
(survivorship bias, measured below). A held stock whose data stops mid-month is sold at its last price and the money sits in cash.
Costs: 10 bp per dollar traded (stress: 30 bp)."""
import sys, json, pandas as pd, numpy as np
sys.path.insert(0,'research2'); from common import A, rf_daily, stats, table
mem=pd.read_csv('/tmp/d2/sp500_membership.csv'); mem['date']=pd.to_datetime(mem['date']); mem=mem.set_index('date').sort_index()['tickers']
days=A['SPY'].dropna().index; days=days[days>='1999-01-01']
P=A.reindex(days)
P.columns=[c.replace('-','.') if c not in('BTC-USD',) else c for c in P.columns]
ME=pd.DatetimeIndex(pd.Series(days,days).groupby(days.to_period('M')).last().values)
def members(d): return mem[:d].iloc[-1].split(',')
# ticker-reuse guard: Yahoo serves today's owner of a ticker. Skip a candidate in a month where its series is clearly not an
# S&P 500 company (63-day median dollar volume under $5M, or zero) and drop known swaps found by inspection.
DV=pd.read_pickle('/tmp/d2/dollarvol.pkl').sort_index().rolling(63,min_periods=20).median()
BAD={'MNST':'2012-01-01'}   # Yahoo's MNST history before 2012 is Hansen Natural, not Monster Worldwide (the S&P member)
GUARD=True
def ok(t,f):
    if not GUARD: return True
    if t in BAD and f<pd.Timestamp(BAD[t]): return False
    if t in DV.columns:
        v=DV[t].asof(f)
        if not (v==v) or v<5e6: return False
    return True
CONTRIB={}
def run(N=10, look=252, skip=0, cost=0.001, start='2001-01-01', universe='top'):
    me=ME[ME>=start]; daily=[]; w_prev=pd.Series(dtype=float); cov=[]; turn=[]; held=[]
    for f,nx in zip(me[:-1],me[1:]):
        i=days.get_loc(f); 
        if i-look<0: continue
        m=[t for t in members(f) if t in P.columns]; cov.append(len(m)/len(members(f)))
        p0=P.loc[f,m]; pl=P.iloc[i-look][m]; ps=P.iloc[i-skip][m]
        sc=(ps/pl-1).replace([np.inf,-np.inf],np.nan).dropna(); sc=sc[p0.reindex(sc.index).notna()]
        if universe=='top': pick=[t for t in sc.sort_values(ascending=False).index if ok(t,f)][:N]
        else: pick=sc.index   # equal weight every visible member (bias check)
        pick=pd.Index(pick); w=pd.Series(1/len(pick),pick); held.append(list(pick))
        to=w.sub(w_prev,fill_value=0).abs().sum(); turn.append(to)
        seg=P.loc[f:nx,pick].ffill()           # delisted mid-month: frozen at last price (=cash, 0% return)
        rel=seg/seg.iloc[0]; val=(rel*w).sum(axis=1)
        for t in pick: CONTRIB.setdefault((N,look,skip),{}).setdefault(t,0.0); CONTRIB[(N,look,skip)][t]+=float(np.log(1+w[t]*(rel[t].iloc[-1]-1)))
        r=val.pct_change().iloc[1:]; r.iloc[0]-=to*cost
        daily.append(r)
        end=rel.iloc[-1]*w; w_prev=end/end.sum()
    ret=pd.concat(daily); return ret, np.mean(cov), np.mean(turn)*12, held
out={}; rows=[]
for N in [5,10]:
    for look,skip,lab in [(126,0,'6-month'),(252,0,'12-month'),(252,21,'12-month skip last month')]:
        ret,cov,to,held=run(N,look,skip); rf=rf_daily(ret.index); s=stats(ret,rf); s['turnover_per_yr']=round(to,1)
        nm=f"Top {N}, {lab}"; rows.append((nm,s)); out[nm]=s
        ret3,_,_,_=run(N,look,skip,cost=0.003); out[nm]['CAGR_at_30bp']=stats(ret3,rf)['CAGR']
        # train/test split
        out[nm]['2001-2012']=stats(ret[ret.index<'2013'],rf)['CAGR']; out[nm]['2013-now']=stats(ret[ret.index>='2013'],rf)['CAGR']
        out[nm]['2013-now_MaxDD']=stats(ret[ret.index>='2013'],rf)['MaxDD']
        if N==10 and look==252 and skip==0: out['held_last_6']=held[-6:]
ew,cov,_,_=run(universe='all'); rf=rf_daily(ew.index)
for b in ['QQQ','SPY','RSP']:
    if b in P.columns:
        rb=P[b].pct_change().reindex(ew.index); rows.append((f"{b} buy & hold",stats(rb,rf))); out[b]=stats(rb,rf)
        out[b]['2001-2012']=stats(rb[rb.index<'2013'],rf)['CAGR']; out[b]['2013-now']=stats(rb[rb.index>='2013'],rf)['CAGR']
rows.append(("Equal-weight all visible members (bias check)",stats(ew,rf))); out['EW_visible']=stats(ew,rf)
out['coverage']=round(cov,3)
c=CONTRIB[(5,252,0)]; out['top5_12m_best_contributors']=sorted(c.items(),key=lambda x:-x[1])[:15]; out['top5_12m_worst_contributors']=sorted(c.items(),key=lambda x:x[1])[:10]
GUARD=False; ng,_,_,_=run(5,252,0); out['top5_12m_without_reuse_guard']=stats(ng,rf_daily(ng.index))['CAGR']; GUARD=True
cv=[]
for f in ME[ME>='2001-01-01'][::12]:
    m=members(f); cv.append((str(f.year),round(sum(t in P.columns for t in m)/len(m),2)))
out['coverage_by_year']=cv
print(table(rows,("CAGR","MaxDD","Sharpe","Worst","Best","Underwater_yrs","turnover_per_yr")))
print(json.dumps({k:v for k,v in out.items() if k not in()},indent=1,default=str))
json.dump(out,open('research2/momentum_results.json','w'),indent=1,default=str)
