import pandas as pd, numpy as np, io, json, sys
p=pd.read_pickle('/tmp/data/prices.pkl'); p=p.drop_duplicates(['t','d'])
W={k:p.pivot(index='d',columns='t',values=k) for k in 'ohlc'}
def stats(r,ann):
    r=r.dropna()
    if len(r)<10: return {}
    eq=(1+r).cumprod(); yrs=len(r)/ann
    return dict(CAGR=round(100*(eq.iloc[-1]**(1/yrs)-1),1), Sharpe=round(r.mean()/r.std()*np.sqrt(ann),2) if r.std()>0 else 0, MaxDD=round(100*(eq/eq.cummax()-1).min(),1))
def split(r,ann,cut,name,extra=None):
    out={}
    for lab,s in [('train',r[r.index<cut]),('test',r[r.index>=cut]),('all',r)]:
        out[lab]=stats(s,ann)
    print(name, json.dumps(out), extra or '')
    return out
RES={}
# ---------- S2 IBS ----------
print("== S2 IBS (cut 2015) ==")
for tk in ['SPY','QQQ']:
    o,h,l,c=[W[k][tk].dropna() for k in 'ohlc']
    idx=c.index; o,h,l=o.reindex(idx),h.reindex(idx),l.reindex(idx)
    ibs=((c-l)/(h-l)).where(h>l,0.5)
    pos=[];s=0
    for v in ibs:
        if s==0 and v<0.2: s=1
        elif s==1 and v>0.8: s=0
        pos.append(s)
    pos=pd.Series(pos,idx,dtype=float)
    hold=c.pct_change()
    trades_yr=pos.diff().abs().sum()/2/(len(idx)/252)
    for cost in [0.0003,0.0010]:
        rA=pos.shift(1)*hold - cost*pos.diff().abs()
        on=o/c.shift(1)-1; idr=c/o-1
        rB=(1+pos.shift(2)*on)*(1+pos.shift(1)*idr)-1 - cost*pos.shift(1).diff().abs()
        RES[f'S2A_{tk}_{cost}']=split(rA,252,'2015',f'{tk} A-sameclose cost{cost*1e4:.0f}bp',f'trades/yr {trades_yr:.1f} inmkt {pos.mean():.0%}')
        RES[f'S2B_{tk}_{cost}']=split(rB,252,'2015',f'{tk} B-nextopen cost{cost*1e4:.0f}bp')
    RES[f'BH_{tk}']=split(hold,252,'2015',f'{tk} buy&hold')
# ---------- S1 weekly reversal ----------
print("== S1 weekly reversal S&P500 (cut 2015) ==")
mem=pd.read_csv('/tmp/data/sp500_membership.csv'); mem['date']=pd.to_datetime(mem['date']); mem=mem.set_index('date').sort_index()
C,O=W['c'],W['o']
days=C['SPY'].dropna().index; days=days[days>='2003-01-01']
wk=pd.Series(days,days).groupby(days.to_period('W')).last().values  # last trading day each week
wk=pd.DatetimeIndex(wk)
pos_in_days={d:i for i,d in enumerate(days)}
rows=[]
for f in wk[:-1]:
    i=pos_in_days[f]
    if i<5 or i+6>=len(days): continue
    d_in,d_out=days[i+1],days[min(i+6,len(days)-1)]
    # exit at open of first day of the following week
    nxt=wk[wk>f]
    if len(nxt)<1: continue
    j=pos_in_days[nxt[0]]
    if j+1>=len(days): continue
    d_out=days[j+1]
    members=mem['tickers'][:f].iloc[-1].split(',')
    members=[m for m in members if m in C.columns]
    r5=(C.loc[f,members]/C.loc[days[i-5],members]-1).dropna()
    r5=r5[np.isfinite(r5)]
    if len(r5)<100: continue
    los=r5.nsmallest(10).index
    tr=(O.loc[d_out,los]/O.loc[d_in,los]-1)
    tr=tr.fillna((C.loc[:d_out,los].ffill().iloc[-1]/O.loc[d_in,los]-1))
    spy=O.loc[d_out,'SPY']/O.loc[d_in,'SPY']-1
    ew=(O.loc[d_out,r5.index]/O.loc[d_in,r5.index]-1).mean()
    rows.append(dict(d=d_in,rev=tr.mean(),spy=spy,ew=ew,n=len(r5)))
R=pd.DataFrame(rows).set_index('d')
print('weeks',len(R),'avg members with data',int(R.n.mean()))
for cost in [0.0010,0.0020]:
    RES[f'S1_{cost}']=split(R.rev-2*cost,52,'2015',f'reversal top10 cost{cost*1e4:.0f}bp/side')
RES['S1_gross']=split(R.rev,52,'2015','reversal gross')
RES['S1_spy']=split(R.spy,52,'2015','SPY same weeks')
RES['S1_ew']=split(R.ew,52,'2015','EW members same weeks')
R.to_csv('/tmp/data/s1_weekly.csv')
# ---------- S3 crypto weekly momentum ----------
print("== S3 crypto weekly momentum (cut 2022) ==")
cc=[c for c in C.columns if c.endswith('-USD')]
X=C[cc]; X=X[X.index>='2017-01-01'].dropna(how='all')
X=X.ffill(limit=3)
ret=X.pct_change()
avail=X.notna().rolling(60).sum()>=60
m28=X/X.shift(28)-1
w=pd.DataFrame(0.0,X.index,cc)
cur=pd.Series(0.0,index=cc)
for d in X.index:
    if d.weekday()==6:  # Sunday close signal
        s=m28.loc[d][avail.loc[d]].dropna()
        s=s[s>0].nlargest(3)
        cur=pd.Series(0.0,index=cc); cur[s.index]=1/3
    w.loc[d]=cur
w_eff=w.shift(2)  # signal at close d -> trade at close d+1 -> earns from d+2 return
for cost in [0.003,0.005]:
    r=(w_eff*ret).sum(axis=1)-cost*w_eff.diff().abs().sum(axis=1)
    r=r[r.index>='2018-01-01']
    RES[f'S3_{cost}']=split(r,365,'2022',f'crypto mom cost{cost*1e4:.0f}bp/side',f'turnover/yr {w_eff.diff().abs().sum(axis=1)[w_eff.index>="2018"].sum()/ (len(r)/365):.1f}x')
btc=ret['BTC-USD'][ret.index>='2018-01-01']
RES['S3_btc']=split(btc,365,'2022','BTC hold')
ewr=ret.where(avail.shift(1)).mean(axis=1); ewr=ewr[ewr.index>='2018-01-01']
RES['S3_ew']=split(ewr,365,'2022','EW universe (daily rebal, no cost)')
json.dump(RES,open('/tmp/data/results.json','w'),indent=1)
