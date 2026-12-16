"""IBS mean-reversion paper account (SPY and QQQ sleeves) on Alpaca paper.
Rules (fixed 2026-12-16, do not change during the test):
  IBS = (price - day low) / (day high - day low), measured about 3:45 PM ET.
  Flat and IBS < 0.2  -> buy at today's close (market-on-close order).
  Long and IBS > 0.8  -> sell at today's close (market-on-close order).
  Each ETF is its own sleeve, 50% of account equity at entry, whole shares.
Runs on weekdays from GitHub Actions. Without Alpaca keys it still logs decisions (shadow mode).
Paper money only. General information, not investment advice.
"""
import json, os, time, csv, urllib.request, datetime as dt
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
TICKERS = ["SPY", "QQQ"]; LO, HI, SLEEVE = 0.2, 0.8, 0.5
KEY, SEC = os.environ.get("ALPACA_KEY_ID"), os.environ.get("ALPACA_SECRET_KEY")
BASE = "https://paper-api.alpaca.markets/v2"
STATE, LOG = "ibs_state.json", "ibs_trades.csv"
UA = {"User-Agent": "Mozilla/5.0"}

def http(url, method="GET", body=None, alpaca=False):
    h = dict(UA)
    if alpaca: h.update({"APCA-API-KEY-ID": KEY, "APCA-API-SECRET-KEY": SEC, "Content-Type": "application/json"})
    req = urllib.request.Request(url, method=method, headers=h, data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"null")

def intraday(t):
    """Today's high, low and last price from Yahoo's consolidated feed."""
    m = http(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=1d&interval=1m")["chart"]["result"][0]["meta"]
    return m["regularMarketDayHigh"], m["regularMarketDayLow"], m["regularMarketPrice"], m.get("regularMarketTime", 0)

def daily_close(t, day):
    r = http(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=10d&interval=1d")["chart"]["result"][0]
    for ts, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]):
        if dt.datetime.fromtimestamp(ts, ET).date().isoformat() == day: return c

def load_state():
    if os.path.exists(STATE): return json.load(open(STATE))
    return {"start": dt.date.today().isoformat(), "shadow_cash": 10000.0, "shadow": {t: {"sh": 0.0} for t in TICKERS}, "last_run": "", "pending": []}

def log(row):
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "ticker", "action", "ibs", "est_price", "close", "alpaca_fill", "qty", "note"])
        if new: w.writeheader()
        w.writerow(row)

def settle_pending(st):
    """Fill in yesterday's official close and Alpaca fill price for logged orders."""
    rows = list(csv.DictReader(open(LOG))) if os.path.exists(LOG) else []
    for r in rows:
        if r["close"] == "" and r["date"] < dt.datetime.now(ET).date().isoformat():
            c = daily_close(r["ticker"], r["date"]); r["close"] = f"{c:.2f}" if c else ""
            oid = r["note"].split("order=")[-1] if "order=" in r["note"] else None
            if oid and KEY:
                try:
                    o = http(f"{BASE}/orders/{oid}", alpaca=True); r["alpaca_fill"] = o.get("filled_avg_price") or o.get("status")
                except Exception as e: r["alpaca_fill"] = f"err {e.__class__.__name__}"
            if c:  # shadow account fills at the official close
                sh = st["shadow"][r["ticker"]]
                if r["action"] == "BUY":
                    alloc = min(st["shadow_cash"], SLEEVE * shadow_equity(st, {tt: (daily_close(tt, r['date']) or 0) for tt in TICKERS})); q = alloc / c * (1 - 0.0003)
                    sh["sh"] = q; st["shadow_cash"] -= alloc
                elif r["action"] == "SELL":
                    st["shadow_cash"] += sh["sh"] * c * (1 - 0.0003); sh["sh"] = 0.0
    if rows:
        with open(LOG, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

def shadow_equity(st, px):
    return st["shadow_cash"] + sum(st["shadow"][t]["sh"] * px.get(t, 0) for t in TICKERS)

def main():
    now = dt.datetime.now(ET); today = now.date().isoformat()
    st = load_state()
    settle_pending(st)
    if st["last_run"] == today:
        print("already ran today"); return
    if KEY:
        clock = http(f"{BASE}/clock", alpaca=True)
        if not clock["is_open"]: print("market closed today"); json.dump(st, open(STATE, "w"), indent=1); return
    elif now.weekday() >= 5: return
    target = now.replace(hour=15, minute=44, second=0, microsecond=0)
    if now > target.replace(minute=49):
        print("too late for a market-on-close order today"); json.dump(st, open(STATE, "w"), indent=1); return
    if now < target: time.sleep((target - now).total_seconds())
    pos = {}
    if KEY:
        for p in http(f"{BASE}/positions", alpaca=True): pos[p["symbol"]] = float(p["qty"])
        equity = float(http(f"{BASE}/account", alpaca=True)["equity"])
    for t in TICKERS:
        h, l, px, _ = intraday(t)
        ibs = (px - l) / (h - l) if h > l else 0.5
        long_now = pos.get(t, 0) > 0 if KEY else st["shadow"][t]["sh"] > 0
        action = "BUY" if (not long_now and ibs < LO) else "SELL" if (long_now and ibs > HI) else "HOLD" if long_now else "FLAT"
        note, qty = "", ""
        if KEY and action in ("BUY", "SELL"):
            qty = int(SLEEVE * equity // px) if action == "BUY" else int(pos[t])
            if qty > 0:
                try:
                    o = http(f"{BASE}/orders", "POST", {"symbol": t, "qty": str(qty), "side": action.lower(), "type": "market", "time_in_force": "cls"}, alpaca=True)
                    note = f"order={o['id']}"
                except Exception as e: note = f"order failed {e.__class__.__name__}"
        log({"date": today, "ticker": t, "action": action, "ibs": f"{ibs:.3f}", "est_price": f"{px:.2f}", "close": "", "alpaca_fill": "", "qty": qty, "note": note})
        print(t, action, f"IBS {ibs:.2f}")
    st["last_run"] = today
    json.dump(st, open(STATE, "w"), indent=1)
    write_report(st)

def write_report(st):
    rows = list(csv.DictReader(open(LOG))) if os.path.exists(LOG) else []
    trades = [r for r in rows if r["action"] in ("BUY", "SELL")]
    last = {r["ticker"]: r for r in rows}
    px = {t: float(last[t]["est_price"]) for t in TICKERS if t in last}
    eq = shadow_equity(st, px)
    lines = ["# IBS paper account (SPY + QQQ)", f"Started {st['start']}. Shadow equity (fills at official close): ${eq:,.0f} from $10,000.",
             f"Orders so far: {len(trades)}. Backtest expectation: about 29 round trips a year per ETF, 0.4-0.6% average per trade, 67-69% winners.",
             "", "| Date | Ticker | Action | IBS | Est. price | Official close | Alpaca fill |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {r['date']} | {r['ticker']} | {r['action']} | {r['ibs']} | {r['est_price']} | {r['close']} | {r['alpaca_fill']} |" for r in rows[-20:]]
    lines += ["", "Paper money only. General information, not investment advice."]
    open("IBS_REPORT.md", "w").write("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
