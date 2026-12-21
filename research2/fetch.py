"""Download daily prices (Yahoo, split/dividend adjusted) and point-in-time S&P 500 membership into /tmp/d2."""
import json, time, io, urllib.request, urllib.parse, pandas as pd, os
from concurrent.futures import ThreadPoolExecutor
H={"User-Agent":"Mozilla/5.0"}; OUT="/tmp/d2"; os.makedirs(OUT,exist_ok=True)
def get(u):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read()
        except Exception: time.sleep(1+2*i)
def yahoo(t, start=473385600):  # 1985
    raw=get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1={start}&period2={int(time.time())+86400}&interval=1d&events=split,div")
    if not raw: return None
    try:
        r=json.loads(raw)["chart"]["result"][0]; q=r["indicators"]["quote"][0]
        adj=r["indicators"].get("adjclose",[{}])[0].get("adjclose")
        df=pd.DataFrame({"c":q["close"]},index=pd.to_datetime(r["timestamp"],unit="s").normalize())
        df["a"]=adj if adj else df["c"]
        return df[~df.index.duplicated(keep="last")].dropna()
    except Exception: return None
name="S&P 500 Historical Components & Changes (Updated).csv"
mem=get("https://raw.githubusercontent.com/fja05680/sp500/master/"+urllib.parse.quote(name)).decode()
open(f"{OUT}/sp500_membership.csv","w").write(mem)
m=pd.read_csv(io.StringIO(mem)); m["date"]=pd.to_datetime(m["date"]); m=m[m.date>="1999-01-01"]
tick=set()
for s in m["tickers"]: tick|=set(s.split(","))
alls=["QQQ","QLD","TQQQ","^NDX","^IRX","SPY","BTC-USD"]+sorted(tick)
with ThreadPoolExecutor(6) as ex: res=list(ex.map(lambda t:(t,yahoo(t.replace(".","-"))),alls))
fr={t:d for t,d in res if d is not None and len(d)>=20}
pd.concat({t:d["a"] for t,d in fr.items()},axis=1).to_pickle(f"{OUT}/adj.pkl")
pd.concat({t:d["c"] for t,d in fr.items()},axis=1).to_pickle(f"{OUT}/close.pkl")
json.dump({"n":len(alls),"got":len(fr),"missing":[t for t,d in res if t not in fr]},open(f"{OUT}/meta.json","w"))
print(len(alls),len(fr))
