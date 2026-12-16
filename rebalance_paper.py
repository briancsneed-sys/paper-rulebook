"""Automated PAPER rebalancing account. No real money. Rules fixed 2026-12-16, do not edit before review.
80% QQQ / 20% BTC-USD. Rebalance back to 80/20 only when BTC's share of the account drifts more than 5 points from 20%.
Costs: 0.01% of each dollar traded in QQQ, 0.2% in BTC. Prices are closes (no dividends). QQQ trading days only (BTC weekend moves roll into Monday).
Usage: python rebalance_paper.py                    (live daily run)
       python rebalance_paper.py --replay 2018-01-02 (self-test from a past date, writes nothing)"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd
A=["QQQ","BTC-USD"]; W={"QQQ":0.8,"BTC-USD":0.2}; BAND=0.05; CASH0=10000.0; COST={"QQQ":0.0001,"BTC-USD":0.002}
D=os.path.dirname(os.path.abspath(__file__))
def fetch(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=946684800&period2={int(time.time())+86400}&interval=1d"
    for k in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
            return pd.Series(r["indicators"]["quote"][0]["close"],index=pd.to_datetime(r["timestamp"],unit="s").normalize()).dropna()
        except Exception: time.sleep(2*(k+1))
    return None
def load():
    d={t:fetch(t) for t in A}
    if any(v is None for v in d.values()): return None
    px=pd.DataFrame(d).dropna(); today=pd.Timestamp.now('UTC').tz_localize(None).normalize()
    return px[px.index<today]          # drop today's unfinished bar
def new_state(d): return {"start":str(d.date()),"cash":CASH0,"units":{c:0.0 for c in A},"last":None,"start_px":None,"inited":False,"rebalances":0}
def value(st,p): return st["cash"]+sum(st["units"][c]*p[c] for c in A)
def trade(st,d,p,val,log,why):
    cur={c:st["units"][c]*p[c] for c in A}; ve=val
    for _ in range(5): ve=val-sum(abs(ve*W[c]-cur[c])*COST[c] for c in A)   # size targets so costs come out of the account, cash stays ~0
    for c in A:
        dv=ve*W[c]-cur[c]
        if abs(dv)<1e-6: continue
        st["units"][c]+=dv/p[c]; st["cash"]-=dv+abs(dv)*COST[c]
        log.append({"date":str(d.date()),"asset":c,"action":"BUY" if dv>0 else "SELL","usd":round(abs(dv),2),"price":round(float(p[c]),2),"why":why})
def step(st,d,p,log):
    val=value(st,p)
    if not st["inited"]: trade(st,d,p,val,log,"initial 80/20"); st["inited"]=True
    elif abs(st["units"]["BTC-USD"]*p["BTC-USD"]/val-W["BTC-USD"])>BAND:
        trade(st,d,p,val,log,"BTC drift > 5 pts"); st["rebalances"]+=1
    st["last"]=str(d.date()); return value(st,p)
def run(px,st,log):
    eq=[]
    for d in px.index[px.index>pd.Timestamp(st["last"] or "1900-01-01")]:
        if d<pd.Timestamp(st["start"]): continue
        if st["start_px"] is None: st["start_px"]={c:float(px.at[d,c]) for c in A}
        eq.append((d,step(st,d,px.loc[d],log)))
    return eq
def live():
    px=load()
    if px is None: print("price fetch failed - skipping this run."); return
    sp=os.path.join(D,"rebalance_state.json")
    st=json.load(open(sp)) if os.path.exists(sp) else new_state(px.index[-1])
    if px.index[-1]<pd.Timestamp(st["start"]): print("Latest price bar is older than the start - data lag, skipping this run."); return
    log=[]; eq=run(px,st,log); d=px.index[-1]; p=px.loc[d]; s0=st["start_px"]; val=value(st,p)
    qqq=CASH0*p["QQQ"]/s0["QQQ"]; hold=CASH0*(0.8*p["QQQ"]/s0["QQQ"]+0.2*p["BTC-USD"]/s0["BTC-USD"])
    json.dump(st,open(sp,"w"),indent=1)
    if log:
        lp=os.path.join(D,"rebalance_trades.csv"); pd.DataFrame(log).to_csv(lp,mode="a",header=not os.path.exists(lp),index=False)
    ep=os.path.join(D,"rebalance_equity.csv")
    if eq: pd.DataFrame([{"date":str(x[0].date()),"equity":round(x[1],2)} for x in eq]).to_csv(ep,mode="a",header=not os.path.exists(ep),index=False)
    he=pd.read_csv(ep); hd=he.tail(60)
    qh=[round(float((px.at[pd.Timestamp(x),"QQQ"]/s0["QQQ"]-1)*100),2) for x in hd["date"]]
    dd=float((he["equity"]/he["equity"].cummax()-1).min()*100)
    wj={"date":str(d.date()),"equity":round(val,2),"pct":round((val/CASH0-1)*100,2),"qqq_pct":round((qqq/CASH0-1)*100,2),"hold_pct":round((hold/CASH0-1)*100,2),
        "positions":[{"t":c.split("-")[0],"usd":round(st["units"][c]*p[c],2),"w":round(st["units"][c]*p[c]/val*100,1)} for c in A],
        "hist":[round((v/CASH0-1)*100,2) for v in hd["equity"]],"qhist":qh}
    json.dump(wj,open(os.path.join(D,"rebalance_widget.json"),"w"))
    L=[f"# Paper rebalancing account (80% QQQ / 20% BTC) - {d.date()}","",
       f"Paper equity ${val:,.0f} ({(val/CASH0-1)*100:+.1f}%) vs QQQ alone ({(qqq/CASH0-1)*100:+.1f}%) vs 80/20 never rebalanced ({(hold/CASH0-1)*100:+.1f}%, before costs) since {st['start']}","",
       f"Worst drop from peak so far: {dd:.1f}% | Rebalances so far: {st['rebalances']} | BTC share now: {st['units']['BTC-USD']*p['BTC-USD']/val*100:.1f}% (target 20%, rebalance outside 15-25%)","",
       "## Positions"]
    for c in A: L.append(f"- {c}: ${st['units'][c]*p[c]:,.0f}")
    L+=[f"- cash: ${st['cash']:,.0f}","","Trades today: "+(", ".join(f"{x['action']} {x['asset']} ${x['usd']:,.0f}" for x in log) or "none"),"",
        "Prices are closes, no dividends. Paper only. General information, not investment advice."]
    open(os.path.join(D,"REBALANCE_REPORT.md"),"w").write("\n".join(L)); print("\n".join(L))
def replay(start):
    px=load(); st=new_state(pd.Timestamp(start)); log=[]; eq=run(px,st,log)
    e=pd.Series([x[1] for x in eq],index=[x[0] for x in eq]); y=len(e)/252; p0=px.loc[e.index[0]]
    q=px.loc[e.index,"QQQ"]/p0["QQQ"]*CASH0; h=(0.8*px.loc[e.index,"QQQ"]/p0["QQQ"]+0.2*px.loc[e.index,"BTC-USD"]/p0["BTC-USD"])*CASH0
    f=lambda s:f"{((s.iloc[-1]/CASH0)**(1/y)-1)*100:.1f}% CAGR, maxDD {((s/s.cummax()-1).min())*100:.0f}%"
    print(f"replay {e.index[0].date()}->{e.index[-1].date()}: 80/20 band {f(e)} | never rebalanced {f(h)} | QQQ {f(q)} | rebalances {st['rebalances']} ({st['rebalances']/y:.1f}/yr)")
if __name__=="__main__":
    replay(sys.argv[2]) if len(sys.argv)>2 and sys.argv[1]=="--replay" else live()
