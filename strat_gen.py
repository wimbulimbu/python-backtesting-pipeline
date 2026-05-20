import pandas as pd
import utils
from datetime import datetime
from zoneinfo import ZoneInfo
from math import comb
from scipy.stats import binomtest
import numpy as np
from statsmodels.sandbox.stats.runs import runstest_1samp
import matplotlib.pyplot as plt

def max_drawdown_R(trade_results):
    x = np.asarray(trade_results, dtype=float)
    if x.size == 0:
        return 0.0
    x = np.nan_to_num(x, nan=0.0)           
    cum = np.cumsum(x)
    peak = np.maximum.accumulate(cum)
    dd = cum - peak                          
    return float(-dd.min())                  


def sharpe_ratio(returns, trades_per_year=None):
    
    retur = np.array(returns)
    mu = retur.mean()
    sigma = retur.std(ddof=1)  

    if sigma == 0:
        return np.nan  

    sharpe = mu / sigma

    if trades_per_year:
        sharpe *= np.sqrt(trades_per_year)

    return sharpe

def plot_equity_curve(trade_results):
    
    equity = np.cumsum(trade_results)

    plt.figure(figsize=(10,5))
    plt.plot(equity, label="Equity Curve", linewidth=5)

    # add rolling max to visualize drawdown
    roll_max = np.maximum.accumulate(equity)
    plt.plot(roll_max, linestyle="--", color="gray", linewidth=1, alpha = 0.6, label="Running Max")

    plt.title("Equity Curve")
    #plt.style.use("dark_background")
    plt.xlabel("Trades")
    plt.ylabel("Equity (RR)")
    plt.legend()
    plt.grid(True)
    #plt.tight_layout()
    #plt.axis("off")
    plt.show()

    return equity

def stats_rr(res):
    trade_df = res
    #raw_trade = trade(df)
    #trade_df = pd.DataFrame(raw_trade)
    trade_list = trade_df['results']

    wins = trade_df[trade_df['results'] > 0]['results'].count()
    losses = trade_df[trade_df['results'] < 0]['results'].count()
    win_sum = trade_df[trade_df['results'] > 0]['results'].sum()
    loss_sum = trade_df[trade_df['results'] < 0]['results'].sum()

    winners = trade_df[trade_df['results'] > 0]['results']
    losers = trade_df[trade_df['results'] < 0]['results']
    
    no_of_trades = len(trade_df)
    results01 = (trade_df['results'] > 0).astype(int)
    trades_per_year = len(trade_df)/5

    k = wins
    n = no_of_trades
    
    if 'rr' in trade_df.columns:
        # use rr directly (p0 = 1/(1+rr))
        assert trade_df['rr'].nunique(dropna=False) == 1, "RR varied; expected constant RR."
        rr_val = float(trade_df['rr'].iloc[0])
        p0 = 1.0 / (1.0 + rr_val)
    else:
        # fall back to distances from price levels (careful: columns are levels, not pips)
        sl_dist = (trade_df['entry'] - trade_df['stoploss']).abs()
        tp_dist = (trade_df['takeprofit'] - trade_df['entry']).abs()
        p0_series = sl_dist / (sl_dist + tp_dist)
        assert p0_series.nunique(dropna=False) == 1, "RR varied; expected constant RR."
        p0 = float(p0_series.iloc[0])

    #binomial
    test = binomtest(k, n, p=p0, alternative="greater")
    bino = test.pvalue

    #confi interval
    c_test = binomtest(k, n)  
    ci = c_test.proportion_ci(confidence_level=0.95, method="exact")

    # runs test
    if results01.nunique() > 1:
        _, run_p = runstest_1samp(results01, correction=True)
    else:
        run_p = np.nan
    # sharpe ratio
    sharpe_rat = sharpe_ratio(trade_list, trades_per_year=trades_per_year) if n > 1 else np.nan

    #win_rate
    win_rate = (wins/no_of_trades) * 100

    #max_drawdown
    max_draw = max_drawdown_R(trade_list)

    #equity curve
    equity_curve = plot_equity_curve(trade_list)

    #pnl
    pnl = win_sum + loss_sum

    #profit factor
    profit_f = win_sum/-loss_sum

    #expectancy
    p_win = len(winners)/no_of_trades
    p_loss = 1 - p_win

    avg_win = winners.mean() if len(winners) > 0 else 0
    avg_loss = -losers.mean() if len(losers) > 0 else 0

    expectancy = (p_win * avg_win) - (p_loss * avg_loss)


    stats = {'pnl' : f'{pnl} RR',
            'win_rate' : win_rate,
            'max_drawdown': max_draw,
            'binomial': bino,
            'c_high' : ci.high,
            'c_low' : ci.low, 
            'run_test' : run_p,
            'sharpe_ratio' : sharpe_rat,
            'total_trades': no_of_trades,
            'profit_factor': profit_f,
            'expectancy' : expectancy
            }
    
    stat_df = pd.DataFrame([stats])

    print(stat_df.round({
    'binomial': 6, 'c_low': 3, 'c_high': 3, 'run_test': 3,
    'sharpe_ratio': 3, 'win_rate': 2, 'max_drawdown': 3
    }).to_string(index=False))

    return stats, equity_curve