"""Monthly adjusted closes for every past/present S&P 500 member (Yahoo's daily endpoint returns one bar for some tickers, monthly works)."""
import json, time, io, urllib.request, urllib.parse, pandas as pd
from concurrent.futures import ThreadPoolExecutor
H={"User-Agent":"Mozilla/5.0"}
def yahoo(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?range=max&interval=1mo&events=split,div"
    for i in range(2):
        try:
            r=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=10).read())["chart"]["result"][0]
            adj=r["indicators"]["adjclose"][0]["adjclose"]
            s=pd.Series(adj,index=pd.to_datetime(r["timestamp"],unit="s")).dropna()
            s.index=s.index.to_period('M'); return s[~s.index.duplicated(keep='last')]
        except urllib.error.HTTPError as e:
            if e.code==404: return None
            time.sleep(2)
        except Exception: time.sleep(2)
m=pd.read_csv('/tmp/d2/sp500_membership.csv'); m["date"]=pd.to_datetime(m["date"]); m=m[m.date>="1999-01-01"]
tick=set()
for s in m["tickers"]: tick|=set(s.split(","))
alls=["QQQ","SPY","RSP","BTC-USD"]+sorted(tick)
with ThreadPoolExecutor(4) as ex: res=list(ex.map(lambda t:(t,yahoo(t.replace(".","-"))),alls))
fr={t:d for t,d in res if d is not None and len(d)>=3}
pd.concat(fr,axis=1).sort_index().to_pickle('/tmp/d2/monthly.pkl')
json.dump({"n":len(alls),"got":len(fr),"missing":[t for t in alls if t not in fr]},open('/tmp/d2/meta_m.json','w'))
print(len(alls),len(fr))
