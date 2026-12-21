"""80/20 QQQ/BTC with the live account's exact rules (rebalance_paper.py), replayed on adjusted prices from BTC's first Yahoo bar."""
import sys, json, pandas as pd, numpy as np
sys.path.insert(0,'.'); sys.path.insert(0,'research2')
import rebalance_paper as rp
from common import A, rf_daily, stats, table
px=A[['QQQ','BTC-USD']].copy(); px=px[px['QQQ'].notna()].ffill().dropna()
st=rp.new_state(pd.Timestamp('2014-09-17')); log=[]; eq=rp.run(px,st,log)
e=pd.Series([x[1] for x in eq],index=[x[0] for x in eq]); r=e.pct_change().dropna(); rf=rf_daily(r.index)
q=px['QQQ'].pct_change().reindex(r.index); b=px['BTC-USD'].pct_change().reindex(r.index)
rows=[("80/20 QQQ/BTC (live rules)",stats(r,rf)),("QQQ buy & hold",stats(q,rf)),("BTC buy & hold",stats(b,rf))]
print(table(rows)); out={n:s for n,s in rows}; out['rebalances']=st['rebalances']
out['2014-2019']={n:stats(x[x.index<'2020'],rf)['CAGR'] for n,x in [('8020',r),('QQQ',q)]}
out['2020-now']={n:stats(x[x.index>='2020'],rf)['CAGR'] for n,x in [('8020',r),('QQQ',q)]}
print(out['2014-2019'],out['2020-now'],st['rebalances'])
json.dump(out,open('research2/btc8020_results.json','w'),indent=1,default=str)
