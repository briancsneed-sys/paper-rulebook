# Scorecard (written 2026-12-16, before any results)

Purpose: decide in advance what counts as working, broken, or too early to tell, so luck isn't read as skill.
Paper money only. General information, not investment advice.

## What a short test can and cannot tell us
- CAN tell (weeks to months): the job runs every day, trades follow the rules, costs are charged, data isn't stale, drawdowns look like the backtest.
- CANNOT tell (needs years or many trades): whether there is an edge over QQQ. At a Sharpe near 0.5 it takes about 16 years to be confident. Slow strategies trade only a few times a year, so each year adds very little evidence.
- So early checkpoints decide only: keep running, review, or stop. They never prove the strategy.

## Rebalancing account (80% QQQ / 20% BTC, 5-point band) - started 2026-12-16
Backtest (2018 to 2026, price-only, with costs): about 20% CAGR, worst drop about -45%, about 3.6 rebalances a year. QQQ alone: about 17%, worst -36%.
- 3 months (2027-03-16): process check only. Keep running unless a rule was not followed or runs were missed 3 or more times.
- 12 months (2027-12-16): compare with QQQ and with the same mix never rebalanced.
  - Keep running: worst drop is no worse than -45% and the account is within 10 points of QQQ.
  - Review (do not change rules, think about resizing or stopping): trailing QQQ by more than 10 points, or a drop worse than -45%.
  - Either way, one year is not proof.
- Judge the rebalancing effect itself (account minus never-rebalanced) only after 12 or more rebalances, about 3 years.
- Reminder: gains here come mostly from owning BTC, not from rebalancing. In taxable accounts every rebalance realizes gains.

## Crypto trend account (BTC/ETH, moving-average trend) - started 2026-12-14
Backtest: about 42% CAGR, worst drop about -51% since 2018 (a lucky stretch for crypto; do not expect this).
- Keep running unless a rule was not followed. Review if the worst drop is worse than -51%.
- Judge against 50/50 BTC+ETH buy-and-hold, not against zero.

## Stock rulebook (V1) - started 2026-12-15
- Formal review 2027-03-15. No rule changes before then. Soft 12-month check 2027-12-15 against QQQ.
- Challenger accounts (what-if changes) are for learning only; do not switch rules on one good quarter.

## Rules for all accounts
1. No rule changes during a test. A change starts a new challenger account, and the original keeps running.
2. About 275 variations have been tested so far across all research. Treat any standout result as probably luck until it repeats forward.
3. If a result sounds too good (for example $26 million or 87% with a Sharpe of 4), assume a simulation, a look-ahead, or luck until shown otherwise.

## IBS account (SPY + QQQ, buy weak closes, sell strong closes) - written 2026-12-16, before any results
Backtest 2015-now, fill at the close, 3 bps costs: SPY 9.9% CAGR / Sharpe 0.84 (hold 12.5% / 0.76); QQQ 16.0% / 1.04 (hold 17.3% / 0.83). In the market about 38% of the time. Expect it to TRAIL buy-and-hold in most years and to win on smoother ride.
- 4 weeks: process check. Every order sent before 3:50 PM ET; Alpaca fills within 0.10% of the official close on average. If fills are worse, the edge is gone; stop.
- 50 completed round trips (about 10 months across both ETFs): keep running if average net per trade is above 0 and win rate is above 55%. Stop if average net per trade is below 0.
- Proof needs about 60-85 trades per ETF (2-3 years). Nothing before that is proof.
- In a taxable account every gain is short-term and taxed as ordinary income; the backtest ignores this.
