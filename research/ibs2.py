import pandas as pd, numpy as np
p=pd.read_pickle('/tmp/data/prices.pkl').drop_duplicates(['t','d'])
W={k:p.pivot(index='d',columns='t',values=k) for k in 'ohlc'}
def run(tk,lo,hi,cost=0.0003,noise=0,seed=0):
    o,h,l,c=[W[k][tk] for k in 'ohlc']; c=c.dropna(); idx=c.index; h,l=h.reindex(idx),l.reindex(idx)
    est=c
    if noise:  # simulate deciding on a 3:50 estimate of the close
        rng=np.random.default_rng(seed); est=c*(1+rng.normal(0,noise,len(c)))
        est=est.clip(l,h)
    ibs=((est-l)/(h-l)).where(h>l,0.5)
    pos=[];s=0
    for v in ibs:
        if s==0 and v<lo: s=1
        elif s==1 and v>hi: s=0
        pos.append(s)
    pos=pd.Series(pos,idx,dtype=float)
    r=pos.shift(1)*c.pct_change()-cost*pos.diff().abs()
    return r.dropna(),pos
def sh(r): return r.mean()/r.std()*np.sqrt(252)
def cagr(r): return 100*((1+r).prod()**(252/len(r))-1)
print("Plateau: Sharpe train/test for entry/exit thresholds (3bp)")
for tk in ['SPY','QQQ','IWM']:
    bh=W['c'][tk].dropna().pct_change().dropna()
    print(tk,'B&H',round(sh(bh[:'2014']),2),round(sh(bh['2015':]),2))
    for lo in [0.1,0.2,0.3]:
        line=[]
        for hi in [0.6,0.7,0.8,0.9]:
            r,_=run(tk,lo,hi); line.append(f"{hi}:{sh(r[:'2014']):.2f}/{sh(r['2015':]):.2f}")
        print('  lo',lo,' '.join(line))
print("Year-by-year, QQQ and SPY (0.2/0.8, 3bp) vs buy&hold, % return")
for tk in ['SPY','QQQ']:
    r,pos=run(tk,0.2,0.8); bh=W['c'][tk].dropna().pct_change().reindex(r.index)
    y=pd.DataFrame({'ibs':(1+r).groupby(r.index.year).prod()-1,'bh':(1+bh).groupby(bh.index.year).prod()-1})*100
    print(tk, 'years IBS beat B&H:',(y.ibs>y.bh).sum(),'of',len(y),'| years IBS positive:',(y.ibs>0).sum())
    print(y.round(1).T.to_string())
    for a,b in [('2003','2008'),('2009','2014'),('2015','2020'),('2021','2026')]:
        s=r[a:b]; bb=bh[a:b]; print(f'  {a}-{b}: IBS CAGR {cagr(s):.1f} Sharpe {sh(s):.2f} | B&H {cagr(bb):.1f} {sh(bb):.2f}')
    tr=pos.diff().fillna(0); n=(tr==1).sum(); print('  round trips',n,'avg hold days',round(pos.sum()/n,1),'avg net per trade %',round(100*r[pos.shift(1)==1].sum()/n,2))
print("Decision on a noisy 3:50 estimate (noise sd 0.15% and 0.3% of price), test-period Sharpe, 20 seeds")
for tk in ['SPY','QQQ']:
    for nz in [0.0015,0.003]:
        v=[sh(run(tk,0.2,0.8,noise=nz,seed=s)[0]['2015':]) for s in range(20)]
        print(tk,nz,'median',round(np.median(v),2),'min',round(min(v),2))
