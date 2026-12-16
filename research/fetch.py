import json, time, io, urllib.request, urllib.parse, pandas as pd, os, sys
from concurrent.futures import ThreadPoolExecutor
H={"User-Agent":"Mozilla/5.0"}; OUT="/tmp/data"; os.makedirs(OUT,exist_ok=True)
def get(u):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read()
        except Exception: time.sleep(1+2*i)
def yahoo(t, start=1009843200):
    raw=get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1={start}&period2={int(time.time())+86400}&interval=1d&events=split,div")
    if not raw: return None
    try:
        r=json.loads(raw)["chart"]["result"][0]; q=r["indicators"]["quote"][0]
        adj=r["indicators"].get("adjclose",[{}])[0].get("adjclose")
        df=pd.DataFrame({"o":q["open"],"h":q["high"],"l":q["low"],"c":q["close"],"v":q["volume"]},index=pd.to_datetime(r["timestamp"],unit="s").normalize())
        df["a"]=adj if adj else df["c"]
        df=df[~df.index.duplicated(keep="last")].dropna(subset=["c"])
        f=df["a"]/df["c"]
        for k in "ohlc": df[k]=df[k]*f
        return df[["o","h","l","c","v"]]
    except Exception: return None
name="S&P 500 Historical Components & Changes (Updated).csv"
mem=get("https://raw.githubusercontent.com/fja05680/sp500/master/"+urllib.parse.quote(name)).decode()
open(f"{OUT}/sp500_membership.csv","w").write(mem)
m=pd.read_csv(io.StringIO(mem)); m["date"]=pd.to_datetime(m["date"]); m=m[m.date>="2003-01-01"]
tick=set()
for s in m["tickers"]: tick|=set(s.split(","))
coins=["BTC","ETH","LTC","BCH","LINK","XRP","DOGE","XTZ","BAT","YFI","MKR","AAVE","DOT","SOL","AVAX","SUSHI","CRV","SHIB","UNI7083","GRT6719"]
alls=["SPY","QQQ","IWM","^VIX"]+[c+"-USD" for c in coins]+sorted(tick)
def one(t):
    return t, yahoo(t.replace(".","-"))
with ThreadPoolExecutor(6) as ex: res=list(ex.map(one,alls))
frames={t:d for t,d in res if d is not None and len(d)>=20}
missing=[t for t,d in res if d is None or len(d)<20]
pd.concat(frames,names=["t","d"]).reset_index().to_pickle(f"{OUT}/prices.pkl")
json.dump({"n":len(alls),"got":len(frames),"missing":missing},open(f"{OUT}/meta.json","w"))
print(len(alls),len(frames),len(missing))
