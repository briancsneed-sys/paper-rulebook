# Higher-frequency strategy tests (2026-12-16)
Rules and pass bar were written in PREREG.md before any data was loaded. Daily Yahoo prices, adjusted. Signals use only data through the signal bar.

| Strategy | Trades | Train (net) | Test (net) | Benchmark test | Verdict |
|---|---|---|---|---|---|
| S1 weekly reversal, 10 worst S&P 500 names | weekly, ~100% turnover | 25.1% CAGR, Sharpe 0.73 | 3.5%, 0.27 | SPY 12.7%, 0.80 | Fail (and survivorship-biased upward: 30% of past members missing) |
| S3 weekly crypto momentum, top 3 of 20 coins | ~33x turnover/yr | 78.9%, 1.09, -92% DD | -4.1%, 0.29 | BTC -1.5%, 0.23 | Fail: loses money at stress costs, -92% drawdown |
| S2 IBS on SPY, fill at close | ~29 round trips/yr | 11.2%, 0.80 | 9.9%, 0.84 | SPY 12.5%, 0.76 | Pass on Sharpe, loses on return |
| S2 IBS on QQQ, fill at close | ~29 round trips/yr | 12.0%, 0.75 | 16.0%, 1.04 | QQQ 17.3%, 0.83 | Pass on Sharpe, loses on return |
| S2 IBS, fill at next open (strict) | same | SPY 0.72, QQQ 0.62 | SPY 0.61, QQQ 0.82 | 0.76 / 0.83 | Fail: the edge lives in the closing auction |

IBS robustness (ibs2.py): every entry/exit threshold pair from 0.1-0.3 / 0.6-0.9 beat buy-and-hold Sharpe in the test period on QQQ and most did on SPY; holds in 4 of 4 six-year blocks on Sharpe; deciding on a noisy 3:45 PM price estimate cuts test Sharpe only slightly (QQQ median 0.95-1.06). It beat buy-and-hold on return in only 8-9 of 25 calendar years; 2020 (QQQ +104%) flatters it.
Per trade (2015-now): SPY 0.39% average, 67% winners; QQQ 0.57%, 69%. About 57-84 trades per ETF are needed for a t-stat of 2, which is 2-3 years.
Costs: base 3 bps per side for IBS, 10 bps stress. Cash earned 0% in the test (T-bill interest would add a little). Taxes ignored: every gain is short-term.
