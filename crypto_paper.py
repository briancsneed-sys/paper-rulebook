"""Automated PAPER crypto trend account. No real money. Rules fixed 2026-12-15, do not edit before review.
50% BTC-USD / 50% ETH-USD. Each coin's target weight = 0.5 x (share of the 50/100/150/200/250/300-day moving averages
that the coin's close is above). Rest stays cash (0% interest). 0.2% cost on every dollar traded. Daily at the UTC close; trades only when a position is 5% of the account off target (or the signal goes to zero).
Usage: python crypto_paper.py                    (live daily run)
       python crypto_paper.py --replay 2024-01-01 (self-test from a past date, writes nothing)"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd
COINS=["BTC-USD","ETH-USD"]; LB=[50,100,150,200,250,300]; CASH0=10000.0; COST=0.002
D=os.path.dirname(os.path.abspath(__file__))
def fetch(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2={int(time.time())+86400}&interval=1d"
    for k in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
            return pd.Series(r["indicators"]["quote"][0]["close"],index=pd.to_datetime(r["timestamp"],unit="s").normalize()).dropna()
        except Exception: time.sleep(2*(k+1))
    return None
def load():
    d={t:fetch(t) for t in COINS}
    if any(v is None for v in d.values()): print("fetch failed"); sys.exit(1)
    px=pd.DataFrame(d).dropna(); today=pd.Timestamp.now('UTC').tz_localize(None).normalize()
    return px[px.index<today]          # drop today's unfinished bar
def weights(px):
    w=pd.DataFrame({c:sum((px[c]>px[c].rolling(n).mean()).astype(float) for n in LB)/len(LB) for c in COINS})*0.5
    return w.where(px.rolling(max(LB)).mean().notna(),0.0)
def new_state(d): return {"start":str(d.date()),"cash":CASH0,"units":{c:0.0 for c in COINS},"last":None,"start_px":None}
def step(st,d,p,w,log):
    val=st["cash"]+sum(st["units"][c]*p[c] for c in COINS)
    for c in COINS:
        tgt=val*w[c]; cur=st["units"][c]*p[c]; dv=tgt-cur
        if (w[c]==0 and cur>1e-9) or abs(dv)>0.05*val:
            st["units"][c]+=dv/p[c]; st["cash"]-=dv+abs(dv)*COST
            log.append({"date":str(d.date()),"coin":c,"action":"BUY" if dv>0 else "SELL","usd":round(abs(dv),2),"price":round(float(p[c]),2),"target_weight":round(float(w[c]),3)})
    st["last"]=str(d.date()); return st["cash"]+sum(st["units"][c]*p[c] for c in COINS)
def run(px,st,w,log):
    eq=[]
    for d in px.index[px.index>pd.Timestamp(st["last"] or "1900-01-01")]:
        if d<pd.Timestamp(st["start"]): continue
        if st["start_px"] is None: st["start_px"]={c:float(px.at[d,c]) for c in COINS}
        eq.append((d,step(st,d,px.loc[d],w.loc[d],log)))
    return eq
def live():
    px=load(); w=weights(px); sp=os.path.join(D,"crypto_state.json")
    st=json.load(open(sp)) if os.path.exists(sp) else new_state(px.index[-1])
    log=[]; eq=run(px,st,w,log); d=px.index[-1]; p=px.loc[d]
    val=st["cash"]+sum(st["units"][c]*p[c] for c in COINS)
    hold=CASH0*sum(0.5*p[c]/st["start_px"][c] for c in COINS) if st["start_px"] else CASH0
    json.dump(st,open(sp,"w"),indent=1)
    if log:
        lp=os.path.join(D,"crypto_trades.csv"); pd.DataFrame(log).to_csv(lp,mode="a",header=not os.path.exists(lp),index=False)
    ep=os.path.join(D,"crypto_equity.csv")
    if eq: pd.DataFrame([{"date":str(x[0].date()),"equity":round(x[1],2)} for x in eq]).to_csv(ep,mode="a",header=not os.path.exists(ep),index=False)
    he=pd.read_csv(ep) if os.path.exists(ep) else pd.DataFrame({"date":[],"equity":[]})
    hd=he.tail(60); b0=st["start_px"]
    hh=[round(float((0.5*sum(px.at[pd.Timestamp(x),c]/b0[c] for c in COINS)-1)*100),2) for x in hd["date"]] if b0 else []
    wj={"date":str(d.date()),"equity":round(val,2),"pct":round((val/CASH0-1)*100,2),"hold_pct":round((hold/CASH0-1)*100,2),
        "positions":[{"t":c.split("-")[0],"usd":round(st["units"][c]*p[c],2),"w":round(float(w.at[d,c])*100,1)} for c in COINS],
        "hist":[round((v/CASH0-1)*100,2) for v in hd["equity"]],"hhist":hh}
    json.dump(wj,open(os.path.join(D,"crypto_widget.json"),"w"))
    L=[f"# Paper crypto trend account - {d.date()}","",f"Paper equity ${val:,.0f} ({(val/CASH0-1)*100:+.1f}%) vs 50/50 BTC+ETH buy-and-hold ({(hold/CASH0-1)*100:+.1f}%) since {st['start']}","",
       "## Positions"]
    for c in COINS: L.append(f"- {c}: target weight {w.at[d,c]*100:.0f}% of account, holding ${st['units'][c]*p[c]:,.0f}")
    L+=[f"- cash: ${st['cash']:,.0f}","","Trades today: "+(", ".join(f"{x['action']} {x['coin']} ${x['usd']:,.0f}" for x in log) or "none"),"","Paper only. General information, not investment advice."]
    open(os.path.join(D,"CRYPTO_REPORT.md"),"w").write("\n".join(L)); print("\n".join(L))
def replay(start):
    px=load(); w=weights(px); st=new_state(pd.Timestamp(start)); log=[]; eq=run(px,st,w,log)
    e=pd.Series([x[1] for x in eq],index=[x[0] for x in eq]); y=len(e)/365; p0=px.loc[e.index[0]]; hold=sum(0.5*px.loc[e.index]/p0.values for _ in [0]) if False else (0.5*px.loc[e.index]/p0).sum(axis=1)*CASH0
    f=lambda s:f"{((s.iloc[-1]/CASH0)**(1/y)-1)*100:.1f}% CAGR, maxDD {((s/s.cummax()-1).min())*100:.0f}%"
    print(f"replay {e.index[0].date()}->{e.index[-1].date()}: trend {f(e)} | 50/50 hold {f(hold)} | trades {len(log)}")
if __name__=="__main__":
    replay(sys.argv[2]) if len(sys.argv)>2 and sys.argv[1]=="--replay" else live()
