"""Automated PAPER rulebook account. No real money, no broker. Rules fixed 2026-12-15.
Rules: SMA200 trend + within 20% of 252d high + top 6-month momentum (skip last 21d), 12 slots equal weight,
sell if close<SMA200 or 30% below peak since entry, new buys only on Fridays and only if QQQ>its SMA200.
10bp cost per side. Run daily after the US close. Writes paper_state.json, trades.csv, equity.csv, REPORT.md.
Usage: python paper_rulebook.py            (live daily run)
       python paper_rulebook.py --replay 2023-01-02 2025-12-31   (history self-test, writes nothing)"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd
UNI="NVDA TSM AVGO MSFT GOOGL AMD PLTR ANET CRWD NET SNOW DDOG NOW CRM ADBE INTU ORCL ASML MU QCOM INTC ARM MRVL TXN SHOP UBER META AMZN AAPL DELL PANW ZS MDB TEAM WDAY CSCO IBM NFLX TSLA AMAT LRCX KLAC ADSK".split()
SL, STOP, CASH0, COST = 12, 0.30, 10000.0, 0.001
BASE={"slots":12,"stop":0.30,"sma":200,"near":0.8,"filter":True}  # the live rules: never edit before the review date
D=os.path.dirname(os.path.abspath(__file__))
def fetch(t, rng="3y"):
    u=(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=0&period2={int(time.time())+86400}&interval=1d" if rng=="max" else f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range={rng}&interval=1d")
    for k in range(4):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
            return pd.Series(r["indicators"]["adjclose"][0]["adjclose"],index=pd.to_datetime(r["timestamp"],unit="s").normalize()).dropna()
        except Exception: time.sleep(2*(k+1))
    return None
def load_all(rng="3y"):
    d={t:fetch(t,rng) for t in UNI+["QQQ"]}
    miss=[t for t,v in d.items() if v is None]
    px=pd.DataFrame({t:v for t,v in d.items() if v is not None}).sort_index()
    return px, miss
def new_state(date,qpx): return {"start":str(date.date()),"cash":CASH0,"positions":{},"qqq_start":float(qpx),"last_run":None,"slots":SL}
def step(px, st, log, cfg=BASE):
    """Apply rules at the last row of px. Mutates st, appends to log (list of dicts). Returns info dict."""
    d=px.index[-1]; last=px.iloc[-1]; q=px["QQQ"]; stk=px.drop(columns="QQQ")
    sma=stk.rolling(cfg["sma"],min_periods=cfg["sma"]).mean().iloc[-1]; hi=stk.rolling(252,min_periods=252).max().iloc[-1]
    mom=(stk.shift(21).iloc[-1]/stk.shift(126).iloc[-1]-1)
    mk=bool(q.iloc[-1]>q.rolling(200,min_periods=200).mean().iloc[-1]); gate=mk or not cfg["filter"]
    elig=(last[stk.columns]>sma)&(last[stk.columns]>=cfg["near"]*hi)&mom.notna()
    acts=[]
    for t in list(st["positions"]):
        p=st["positions"][t]; c=last.get(t,np.nan)
        if np.isnan(c): continue
        p["peak"]=max(p["peak"],float(c))
        why=None
        if c<sma[t]: why="below 200-day"
        elif c<(1-cfg["stop"])*p["peak"]: why=f"{cfg['stop']*100:.0f}% trailing stop"
        if why:
            proceeds=p["shares"]*c*(1-COST); st["cash"]+=proceeds
            log.append({"date":str(d.date()),"ticker":t,"action":"SELL","price":round(float(c),2),"ret_pct":round((c/p["entry"]-1)*100,1),"reason":why})
            acts.append(f"SELL {t} ({why}, {(c/p['entry']-1)*100:+.0f}%)"); del st["positions"][t]
    eq=st["cash"]+sum(p["shares"]*last[t] for t,p in st["positions"].items())
    if d.weekday()==4 and gate and len(st["positions"])<cfg["slots"]:
        cand=mom[elig].drop(labels=list(st["positions"]),errors="ignore").sort_values(ascending=False)
        for t in cand.index[:cfg["slots"]-len(st["positions"])]:
            amt=min(eq/cfg["slots"], st["cash"]/(1+COST))
            if amt<=0: break
            c=float(last[t]); st["cash"]-=amt*(1+COST)
            st["positions"][t]={"shares":amt/c,"entry":c,"peak":c,"entry_date":str(d.date())}
            log.append({"date":str(d.date()),"ticker":t,"action":"BUY","price":round(c,2),"ret_pct":"","reason":"rules met"}); acts.append(f"BUY {t}")
    eq=st["cash"]+sum(p["shares"]*last[t] for t,p in st["positions"].items())
    st["last_run"]=str(d.date())
    watch=mom[elig].drop(labels=list(st["positions"]),errors="ignore").sort_values(ascending=False).head(5)
    return {"date":d,"equity":eq,"qqq":float(q.iloc[-1]),"mkt_ok":mk,"acts":acts,"watch":list(watch.index),"last":last}

def shadow(px, start, cfg):
    """Stateless challenger: what the account would be if it had started on the same day with these rules."""
    days=px.index[px.index>=pd.Timestamp(start)]
    if len(days)==0: return CASH0,0,0
    st=new_state(days[0],px.loc[days[0],"QQQ"]); log=[]; info=None
    for d in days: info=step(px.loc[:d],st,log,cfg)
    return info["equity"], len(log), len(st["positions"])
def challengers(px, start):
    p=os.path.join(D,"challengers.json"); out=[]
    if not os.path.exists(p): return out
    for c in json.load(open(p)):
        cfg={**BASE,**c["cfg"]}; e,n,o=shadow(px,start,cfg); out.append({"name":c["name"],"why":c.get("why",""),"added":c.get("added",""),"pct":(e/CASH0-1)*100,"trades":n,"open":o})
    return out
def health(info, miss, today):
    flags=[]; tp=os.path.join(D,"trades.csv"); ep=os.path.join(D,"equity.csv")
    if miss: flags.append("price data missing for: "+", ".join(miss))
    if (pd.Timestamp(today)-info["date"]).days>4: flags.append("stale prices: last bar "+str(info["date"].date()))
    stats="no closed trades yet"
    if os.path.exists(tp):
        t=pd.read_csv(tp); s=t[(t["action"]=="SELL")&t["ret_pct"].notna()]; r=pd.to_numeric(s["ret_pct"],errors="coerce").dropna()
        if len(r):
            w=r[r>0]; l=r[r<=0]; stats=f"{len(r)} closed trades, win rate {len(w)/len(r)*100:.0f}% (backtest ~38%), avg win {w.mean() if len(w) else 0:+.0f}% (~+41%), avg loss {l.mean() if len(l) else 0:+.0f}% (~-8%)"
            if len(r)>=30:
                if not 25<=len(w)/len(r)*100<=50: flags.append("win rate outside 25-50% band")
                if len(l) and l.mean()<-15: flags.append("average loss worse than -15%")
    if os.path.exists(ep):
        e=pd.read_csv(ep)["equity"]
        if len(e) and (e/e.cummax()-1).min()<-0.40: flags.append("drawdown past -40%")
    n=len(pd.read_csv(tp)) if os.path.exists(tp) else 0
    status="INVESTIGATE: "+"; ".join(flags) if flags else ("too early to judge, run it and change nothing" if n<30 else "on track")
    return status, stats
def report(st, info, log_tail, hs=None, ch=None):
    q0=st["qqq_start"]; e=info["equity"]
    L=[f"# Paper rulebook - {info['date'].date()}","",f"Paper equity ${e:,.0f} ({(e/CASH0-1)*100:+.1f}%) vs QQQ {(info['qqq']/q0-1)*100:+.1f}% since {st['start']}",
       f"Market filter (QQQ above 200-day): {'ON, new buys allowed' if info['mkt_ok'] else 'OFF, no new buys'}","",f"Actions today: {', '.join(info['acts']) or 'none'}","","## Open paper positions"]
    for t,p in st["positions"].items():
        c=info["last"][t]; L.append(f"- {t}: {(c/p['entry']-1)*100:+.0f}% since {p['entry_date']} (stop at {p['peak']*(1-STOP):.2f})")
    if not st["positions"]: L.append("- none (cash)")
    if hs: L+=["","## Health",f"Status: {hs[0]}",hs[1]]
    if ch: L+=["","## Challengers (same start date, same data; for comparison only, live rules do not change before 2027-03-15)",f"- LIVE rules: {(e/CASH0-1)*100:+.1f}%"]+[f"- {c['name']}: {c['pct']:+.1f}% ({c['trades']} trades, {c['open']} open) - {c['why']}" for c in ch]
    L+=["",f"Next buy candidates if a slot opens (Fridays only): {', '.join(info['watch']) or 'none'}","","Paper only. General information, not investment advice."]
    return "\n".join(L)
def live():
    px,miss=load_all()
    if "QQQ" in miss or len(miss)>8: print("Data fetch failed:",miss); sys.exit(1)
    sp=os.path.join(D,"paper_state.json")
    if os.path.exists(sp): st=json.load(open(sp))
    else: st=new_state(px.index[-1],px["QQQ"].iloc[-1])
    if px.index[-1]<pd.Timestamp(st["start"]): print("Latest price bar",px.index[-1].date(),"is older than the start",st["start"],"- data lag, skipping this run."); return
    again=st["last_run"]==str(px.index[-1].date())
    log=[]; info=step(px,st,log)
    hs=health(info,miss,pd.Timestamp.today().normalize()); ch=challengers(px,st["start"])
    json.dump(st,open(sp,"w"),indent=1)
    if log:
        lp=os.path.join(D,"trades.csv"); pd.DataFrame(log).to_csv(lp,mode="a",header=not os.path.exists(lp),index=False)
    ep=os.path.join(D,"equity.csv")
    if not again: pd.DataFrame([{"date":str(info["date"].date()),"equity":round(info["equity"],2),"qqq_px":round(info["qqq"],2)}]).to_csv(ep,mode="a",header=not os.path.exists(ep),index=False)
    rep=report(st,info,log,hs,ch); open(os.path.join(D,"REPORT.md"),"w").write(rep); print(rep)
    eqh=pd.read_csv(ep) if os.path.exists(ep) else pd.DataFrame(columns=["date","equity","qqq_px"])
    json.dump({"date":str(info["date"].date()),"equity":round(info["equity"],2),"pct":round((info["equity"]/CASH0-1)*100,2),"qqq_pct":round((info["qqq"]/st["qqq_start"]-1)*100,2),"mkt_ok":info["mkt_ok"],"cash":round(st["cash"],2),
      "positions":[{"t":t,"pct":round((float(info["last"][t])/p["entry"]-1)*100,1),"since":p["entry_date"]} for t,p in st["positions"].items()],"watch":info["watch"],"acts":info["acts"],
      "hist":[round((v/CASH0-1)*100,2) for v in eqh["equity"].tail(60)],"qhist":[round((q/st["qqq_start"]-1)*100,2) for q in eqh["qqq_px"].tail(60)]},open(os.path.join(D,"widget.json"),"w"))
def replay(a,b):
    px,_=load_all("max"); px=px.dropna(subset=["QQQ"]); days=px.index[(px.index>=a)&(px.index<=b)]
    st=new_state(days[0],px.loc[days[0],"QQQ"]); log=[]; eqs=[]
    for d in days:
        info=step(px.loc[:d],st,log); eqs.append(info["equity"])
    e=pd.Series(eqs,index=days); r=e.pct_change().dropna(); y=len(days)/252
    print(f"replay {days[0].date()}->{days[-1].date()}: paper CAGR {((e.iloc[-1]/CASH0)**(1/y)-1)*100:.1f}%  QQQ CAGR {((px.loc[days[-1],'QQQ']/px.loc[days[0],'QQQ'])**(1/y)-1)*100:.1f}%  trades {len(log)}  maxDD {((e/e.cummax()-1).min())*100:.0f}%")
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--replay": replay(pd.Timestamp(sys.argv[2]),pd.Timestamp(sys.argv[3]))
    else: live()
