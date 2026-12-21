# Leveraged QQQ with a 200-day filter, and concentrated momentum (2026-12-21)
Research only. No paper account was changed. Scripts: `fetch.py`, `fetch_volume.py`, `leverage.py`, `momentum.py`, `btc8020.py`, `compare.py` (data goes to /tmp/d2).

## Headline, 2001 to now (QQQ adjusted, signals use only past data)
| Strategy | CAGR | Max drawdown | Sharpe | Worst year | Edge over QQQ, t-stat |
|---|---|---|---|---|---|
| QQQ buy & hold | 10.3% | -69% | 0.45 | -42% (2008) | |
| QLD + 200-day filter | 14.4% | -46% | 0.53 | -35% (2022) | 1.3 |
| TQQQ + 200-day filter | 17.6% | -62% | 0.55 | -49% (2022) | 2.0 |
| TQQQ held (simulated) | 5.9% | -99.6% | 0.42 | -90% (2001) | |
| Momentum top 5, 6-month | 15.3% | -71% | 0.54 | -36% (2008) | 1.3 |
| Momentum top 5, 12-month | 13.7% | -73% | 0.49 | -64% (2008) | 1.0 |
| Momentum top 10, 6-month | 13.2% | -67% | 0.51 | -45% (2008) | 0.9 |
| Momentum top 10, 12-month | 12.8% | -65% | 0.49 | -52% (2008) | 0.8 |
| Equal-weight S&P 500 (RSP) | 11.1% | -60% | 0.55 | -40% (2008) | |

## Same window as the 80/20 account, Sep 2014 to now
| Strategy | CAGR | Max drawdown | Sharpe | Worst year | t vs QQQ |
|---|---|---|---|---|---|
| QQQ buy & hold | 17.8% | -35% | 0.76 | -33% (2022) | |
| QLD + 200-day filter | 19.8% | -46% | 0.65 | -35% (2022) | 0.9 |
| TQQQ + 200-day filter | 24.8% | -62% | 0.66 | -49% (2022) | 1.6 |
| TQQQ held (simulated) | 32.7% | -81% | 0.73 | -79% (2022) | 2.4 |
| Momentum top 5, 6-month | 20.2% | -47% | 0.64 | -19% (2018) | 0.7 |
| Momentum top 10, 12-month | 17.0% | -52% | 0.58 | -23% (2018) | 0.3 |
| 80/20 QQQ/BTC (live account rules) | 27.9% | -45% | 1.04 | -40% (2022) | 2.4 |

Sharpe is excess return over T-bills. t-stat is on the monthly return difference vs QQQ; 2 is the usual bar for "probably not luck".

## Leverage: what the numbers depend on
- Simulation: daily L x QQQ return, minus (L-1) x (T-bill + 0.5%) financing, minus the fund's expense ratio. Calibrated against the real funds: sim 39.3% vs real TQQQ 39.2% CAGR since 2010, sim 23.9% vs real QLD 23.7% since 2006.
- Signal at the close, trade at the next close, 10 bp per switch, cash earns T-bills. About 7 switches a year, in the market about 74% of the time.
- **Start date is decisive.** TQQQ + filter from Jan 2000: 12.2% CAGR, -89% drawdown, -67% in 2000. From Jan 2001: 17.6%, -62%. The filter did not get out of the 2000 crash in time; starting one year later skips it.
- **Timing detail swings it.** Trading at the signal close instead of the next close: 9.1% vs 12.2% (2000 to now). Noise of that size from a one-day change means the precise number is not reliable.
- **SMA length:** 50 to 300 days on TQQQ (2000 to now) gives 6.7% to 16.5% CAGR, drawdowns -62% to -96%. 200 is a popular, pre-published choice (Faber 2007), not tuned here, but the spread shows how fragile it is.
- 2000 to 2009: TQQQ + filter lost 4.7% a year. 2010 to now: it trailed just holding TQQQ (25% vs 40%) and had a lower Sharpe than plain QQQ. The filter is insurance against a 2000-style crash, and it pays its premium in bull markets and in choppy years like 2022 (-49%).
- Financing stress: at a 2% spread instead of 0.5%, TQQQ + filter falls from 12.2% to 9.7% (2000 to now).
- Nasdaq-100 index back to 1986 (no dividends): QQQ 13.9%, QLD + filter 15.4%, TQQQ + filter 16.6% with -88% drawdown.

## Momentum: what the numbers depend on
- Universe: S&P 500 members as of each month end (fja05680/sp500). Equal-weight top N by trailing return, rebalanced at month-end close, 10 bp per dollar traded, ~9-12x turnover a year. At 30 bp it loses about 2 points a year.
- **Survivorship:** Yahoo has 749 of 1,237 names ever in the index since 1999. Coverage of members is 60% in 2001-2005, 70% by 2012, 98% now. Check: equal-weighting every visible member gives 11.3% vs the real RSP 11.1% (2003+), so the bias for a broad basket looks small (0.2-0.4 pts/yr after RSP's fee). It could be larger for top-5 picks, since missing names include high flyers that later collapsed.
- **Reused tickers:** Yahoo serves today's owner of a ticker. Found and excluded: MNST before 2012 (Hansen Natural's history, not Monster Worldwide), and months where a series had near-zero dollar volume (EP, CPWR). The guard moved top 5 / 12-month from 14.9% to 13.7% and flipped which lookback "wins", which is a sign the ranking between variants is noise.
- **Split test:** 2001-2012 the variants made 5.5-8.2% vs QQQ 0.6% but vs equal-weight 9.4%. 2013-now they made 15.5-22.4% vs QQQ 19.2%. The full-period "beat" is mostly QQQ's bad 2001-2002 start, not stock picking.
- Recent picks are concentrated in one theme (memory and storage: SNDK, MU, WDC, STX), and 2026 is the best year for the top-5 variants.

## Overfitting and caveats
- This round ran about 50 variations (windows, lookbacks, SMA lengths, timing, costs). Project total is now about 335. Only pre-chosen rules (200-day, top 5/10, 6/12-month) are in the headline tables.
- None of these strategies clears t = 2 in the 2014+ window except TQQQ held and 80/20 BTC, and both are mostly "owned the asset that went up most", which is hindsight.
- Taxes ignored. Both strategies realize short-term gains often; in a taxable account that can cost several points a year.
- No dividends on the momentum benchmark gap (all series are dividend-adjusted, so this is consistent).
