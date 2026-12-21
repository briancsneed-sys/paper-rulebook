import json, time, urllib.request, urllib.parse, pandas as pd
from concurrent.futures import ThreadPoolExecutor
H={"User-Agent":"Mozilla/5.0"}
def yahoo(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1=473385600&period2={int(time.time())+86400}&interval=1d&events=split,div"
    for i in range(2):
        try:
            r=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=10).read())["chart"]["result"][0]
            q=r["indicators"]["quote"][0]; adj=r["indicators"].get("adjclose",[{}])[0].get("adjclose")
            df=pd.DataFrame({"c":q["close"]},index=pd.to_datetime(r["timestamp"],unit="s").normalize()); df["a"]=adj if adj else df["c"]
            return df[~df.index.duplicated(keep="last")].dropna()
        except urllib.error.HTTPError as e:
            if e.code==404: return None
            time.sleep(2)
        except Exception: time.sleep(2)
meta=json.load(open('/tmp/d2/meta.json')); miss=meta['missing']+["RSP"]
with ThreadPoolExecutor(4) as ex: res=list(ex.map(lambda t:(t,yahoo(t.replace(".","-"))),miss))
got={t:d for t,d in res if d is not None and len(d)>=20}
A=pd.read_pickle('/tmp/d2/adj.pkl'); C=pd.read_pickle('/tmp/d2/close.pkl')
if got:
    A=pd.concat([A,pd.concat({t:d["a"] for t,d in got.items()},axis=1)],axis=1); C=pd.concat([C,pd.concat({t:d["c"] for t,d in got.items()},axis=1)],axis=1)
A.to_pickle('/tmp/d2/adj.pkl'); C.to_pickle('/tmp/d2/close.pkl')
meta['missing']=[t for t in miss if t not in got]; meta['got']=A.shape[1]; json.dump(meta,open('/tmp/d2/meta.json','w'))
print(len(got), meta['got'], len(meta['missing']))
