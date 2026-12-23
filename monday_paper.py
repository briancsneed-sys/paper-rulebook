"""Automated PAPER accounts for the red-Monday switch. No real money. Rules fixed 2026-12-23, do not edit before review.
Two $10,000 accounts, same signals: "2x" uses SSO, "3x" uses UPRO. Both hold SPY by default.
- Monday closes below the previous close (SPY price, dividends ignored): switch SPY -> SSO/UPRO at Monday's close.
- Wednesday's close: switch back to SPY. If Wednesday is a scheduled market holiday, switch back at Tuesday's close.
  If the market is shut unexpectedly, switch back at the next close.
- Green or flat Monday, or no trading on Monday: do nothing.
Costs: 0.04% of the account per switch (0.02% on each of the two legs). Dividends are reinvested at the ex-date close.
Daily returns are computed inside one download, so later fund splits cannot corrupt the saved balances.
Usage: python monday_paper.py                    (live daily run)
       python monday_paper.py --replay 2009-06-25 (self-test from a past date, writes nothing)"""
import json, os, sys, time, urllib.request
import pandas as pd
FUND={"2x":"SSO","3x":"UPRO"}; T=["SPY","SSO","UPRO"]; CASH0=10000.0; SWITCH=0.0004
D=os.path.dirname(os.path.abspath(__file__))
FIXED_HOLIDAYS={(1,1),(6,19),(7,4),(12,25)}   # the only scheduled holidays that can fall on a Wednesday
def fetch(t):
    u=f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=946684800&period2={int(time.time())+86400}&interval=1d&events=div"
    for k in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
            day=lambda s:pd.to_datetime(s,unit="s").normalize()
            c=pd.Series(r["indicators"]["quote"][0]["close"],index=day(r["timestamp"]),dtype=float)
            c=c.groupby(level=0).last()       # last non-empty value for a date
            v=pd.Series(0.0,index=c.index)
            for x in r.get("events",{}).get("dividends",{}).values():
                if day(x["date"]) in v.index: v[day(x["date"])]+=x["amount"]
            return c,v
        except Exception: time.sleep(2*(k+1))
    return None
def load():
    d={t:fetch(t) for t in T}
    if any(v is None for v in d.values()): return None
    px=pd.DataFrame({t:d[t][0] for t in T}); dv=pd.DataFrame({t:d[t][1] for t in T}).reindex(px.index).fillna(0.0)
    today=pd.Timestamp.now('UTC').tz_localize(None).normalize()
    return px[px.index<today],dv[px.index<today]          # drop today's unfinished bar
def new_state(d): return {"start":str(d.date()),"last":str(d.date()),"spy":CASH0,"acct":{k:{"equity":CASH0,"in_fund":False,"windows":0} for k in FUND},"open":None}
def exit_now(d):
    if d.dayofweek>=2: return True
    n=d+pd.Timedelta(days=1)
    return d.dayofweek==1 and (n.month,n.day) in FIXED_HOLIDAYS
def red_monday(d,c,c0): return d.dayofweek==0 and c<c0
def step(st,d,prev,px,dv,log):
    r={t:(px.at[d,t]+dv.at[d,t])/px.at[prev,t]-1 for t in T}
    st["spy"]*=1+r["SPY"]
    for k,f in FUND.items():
        a=st["acct"][k]; a["equity"]*=1+r[f if a["in_fund"] else "SPY"]
    if st["open"] and exit_now(d):
        o=st["open"]; row={"entry":o["entry"],"exit":str(d.date()),"monday_pct":o["monday_pct"],"spy_pct":round((st["spy"]/o["spy"]-1)*100,3)}
        for k in FUND:
            a=st["acct"][k]; a["equity"]*=1-SWITCH; a["in_fund"]=False; a["windows"]+=1
            row[k+"_pct"]=round((a["equity"]/o[k]-1)*100,3)          # after both switch costs
        log.append(row); st["open"]=None
    elif st["open"] is None and red_monday(d,px.at[d,"SPY"],px.at[prev,"SPY"]):
        st["open"]={"entry":str(d.date()),"monday_pct":round(float(px.at[d,"SPY"]/px.at[prev,"SPY"]-1)*100,3),"spy":st["spy"],**{k:st["acct"][k]["equity"] for k in FUND}}
        for k in FUND: a=st["acct"][k]; a["equity"]*=1-SWITCH; a["in_fund"]=True
    st["last"]=str(d.date())
def run(px,dv,st,log):
    eq=[]; prev=pd.Timestamp(st["last"])
    if prev not in px.index or px.loc[prev].isna().any(): return eq,f"price for {prev.date()} is missing"
    for d in px.index[px.index>prev]:
        if px.loc[d].isna().any(): return eq,f"price for {d.date()} is incomplete"    # wait for it, never skip a possible Monday
        step(st,d,prev,px,dv,log); prev=d
        eq.append({"date":str(d.date()),"SPY":round(st["spy"],2),**{k:round(st["acct"][k]["equity"],2) for k in FUND}})
    return eq,None
def append(name,rows):
    p=os.path.join(D,name)
    if rows: pd.DataFrame(rows).to_csv(p,mode="a",header=not os.path.exists(p),index=False)
def live():
    got=load()
    if got is None: print("price fetch failed - skipping this run."); return
    px,dv=got; sp=os.path.join(D,"monday_state.json"); log=[]
    if os.path.exists(sp): st=json.load(open(sp)); eq,wait=run(px,dv,st,log)
    else:
        st=new_state(px.dropna().index[-1]); wait=None; eq=[{"date":st["start"],"SPY":CASH0,**{k:CASH0 for k in FUND}}]
    append("monday_trades.csv",log); append("monday_equity.csv",eq); json.dump(st,open(sp,"w"),indent=1)
    he=pd.read_csv(os.path.join(D,"monday_equity.csv")); pc=lambda x:f"{(x/CASH0-1)*100:+.1f}%"
    dd=lambda c:f"{(he[c]/he[c].cummax()-1).min()*100:.1f}%"
    hd=he.tail(60); rel=lambda c:[round((x/CASH0-1)*100,2) for x in hd[c]]      # feed for the phone widget
    wj={"date":st["last"],"spy_pct":round((st["spy"]/CASH0-1)*100,2),"accounts":[{"k":k,"fund":f,"holding":f if st["acct"][k]["in_fund"] else "SPY",
        "pct":round((st["acct"][k]["equity"]/CASH0-1)*100,2),"equity":round(st["acct"][k]["equity"],2),"hist":rel(k)} for k,f in FUND.items()],"shist":rel("SPY")}
    json.dump(wj,open(os.path.join(D,"monday_widget.json"),"w"))
    L=[f"# Paper red-Monday accounts - {st['last']}","",f"Each started with $10,000 on {st['start']}. Windows completed: {st['acct']['2x']['windows']}","",
       "| Account | Balance | Return | Worst drop | Holding now |","|---|---|---|---|---|"]
    for k,f in FUND.items():
        a=st["acct"][k]; L.append(f"| {k} ({f}) | ${a['equity']:,.0f} | {pc(a['equity'])} | {dd(k)} | {f if a['in_fund'] else 'SPY'} |")
    L+=[f"| SPY only | ${st['spy']:,.0f} | {pc(st['spy'])} | {dd('SPY')} | SPY |","",
        "Red Monday: switch SPY to the fund at Monday's close, back at Wednesday's close. Otherwise hold SPY.",
        "Fills are official closes. A real order has to be placed just before the close, so near-flat Mondays could differ.",
        "Dividends reinvested, switch costs included, taxes ignored. Paper only. General information, not investment advice."]
    if wait: L+=["",f"WAITING FOR DATA: {wait}. The accounts catch up once it appears."]
    open(os.path.join(D,"MONDAY_REPORT.md"),"w").write("\n".join(L)+"\n"); print("\n".join(L))
def replay(start,quiet=False):
    px,dv=load(); full=px.dropna(); s=full.index[full.index>=pd.Timestamp(start)][0]; st=new_state(s); log=[]
    eq,wait=run(px,dv,st,log); e=pd.DataFrame(eq).set_index("date"); y=(pd.Timestamp(e.index[-1])-s).days/365.25
    print(f"replay {s.date()}->{e.index[-1]} windows {len(log)} waiting: {wait}")
    for c in ["SPY",*FUND]: print(f"  {c}: {((e[c].iloc[-1]/CASH0)**(1/y)-1)*100:.2f}% a year, worst drop {(e[c]/e[c].cummax()-1).min()*100:.1f}%")
    return e,pd.DataFrame(log)
if __name__=="__main__":
    if len(sys.argv)>2 and sys.argv[1]=="--replay": replay(sys.argv[2])
    else: live()
