# Pre-registration: higher-frequency strategies (written 2026-12-16 before seeing any data)
Splits: stocks/ETFs train 2003-2014, test 2015-now. Crypto train 2018-2021, test 2022-now.
Signals use only data through the signal bar's close. Fills at the NEXT bar (open for stocks, close for crypto) unless stated.
Pass bar (all must hold): net of base costs, Sharpe above the benchmark in BOTH train and test; still positive return net of stress costs; holds in both legs of the universe where there are two.
S1 Weekly short-term reversal, S&P 500 (point-in-time members): every Friday rank members by 5-day return, buy the 10 worst at Monday open, equal weight, sell the next Monday open. Costs 10 bps/side base, 20 stress. Benchmark SPY.
S2 IBS mean reversion on SPY and QQQ: IBS=(close-low)/(high-low). If IBS<0.2, buy; exit when IBS>0.8. Variant A fills at the same close (needs a market-on-close order using a near-close estimate); variant B fills at next open (strict). Costs 3 bps/side base, 10 stress. Benchmark buy-and-hold same ETF.
S3 Weekly crypto momentum, ~20 Alpaca-tradable coins: each week rank by 28-day return, hold top 3 with positive 28-day return (else cash), equal weight, fill at next daily close. Costs 0.30%/side base, 0.50 stress. Benchmarks BTC hold and equal-weight hold of the universe.
Counts as 3 strategies, 4 variants. Running tally of tests across the project before this: ~275.
