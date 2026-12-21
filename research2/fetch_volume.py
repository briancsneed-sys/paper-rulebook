"""Ticker-reuse guard: fetch daily volume for every name that ever ranks top 30 by 6- or 12-month return,
so a month where the Yahoo series is obviously not an S&P 500 company (median dollar volume < $20M/day) can be excluded."""
import sys, json, time, urllib.request, urllib.parse, pandas as pd
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'research2')
exec(open('research2/momentum.py').read().split('lastvalid=')[0])
cand=set()
for f in ME[ME>='2001-01-01']:
    i=days.get_loc(f); m=[t for t in members(f) if t in P.columns]
    for look in (126,252):
        cand|=set((P.loc[f,m]/P.iloc[i-look][m]-1).dropna().nlargest(30).index)
H={"User-Agent":"Mozilla/5.0"}
def vol(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t.replace('.','-'))}?period1=915148800&period2={int(time.time())+86400}&interval=1d"
    for i in range(2):
        try:
            r=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=10).read())["chart"]["result"][0]; q=r["indicators"]["quote"][0]
            s=pd.Series([ (c or 0)*(v or 0) for c,v in zip(q["close"],q["volume"])],index=pd.to_datetime(r["timestamp"],unit="s").normalize())
            return s[~s.index.duplicated(keep='last')]
        except Exception: time.sleep(2)
with ThreadPoolExecutor(4) as ex: res=list(ex.map(lambda t:(t,vol(t)),sorted(cand)))
pd.concat({t:s for t,s in res if s is not None and len(s)>20},axis=1).to_pickle('/tmp/d2/dollarvol.pkl')
print(len(cand), sum(s is not None and len(s)>20 for t,s in res))
