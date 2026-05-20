import pandas as pd
import utils
import sqlite3

conn = sqlite3.connect('script.db')
strategy_name = 'reversal'

print('DB CONNECTED...')

pair_list = ['EUR_USD', 'GBP_USD', 'EUR_JPY', 'USD_JPY', 'AUD_USD', 'USD_CHF',
    'GBP_JPY', 'USD_CAD', 'EUR_GBP', 'EUR_CHF', 'AUD_JPY', 'NZD_USD', 'CHF_JPY', 'EUR_AUD', 'CAD_JPY', 'GBP_AUD', 
    'EUR_CAD', 'AUD_CAD', 'GBP_CAD', 'AUD_NZD', 'NZD_JPY', 'AUD_CHF', 'GBP_NZD', 'EUR_NZD', 'CAD_CHF', 'NZD_CAD', 'NZD_CHF', 
    'GBP_CHF']

def strong_bull_can(candle, candle_strength=0.5):
    eps = 1e-12
    can_range = max(eps, (candle['mid_h'] - candle['mid_l']))
    can_body = abs(candle['mid_o'] - candle['mid_c'])

    return (candle['mid_c'] > candle['mid_o']) and (can_body/can_range >= candle_strength)

def strong_bear_can(candle, candle_strength=0.5):
    eps = 1e-12
    can_range = max(eps, (candle['mid_h'] - candle['mid_l']))
    can_body = abs(candle['mid_o'] - candle['mid_c'])

    return (candle['mid_c'] < candle['mid_o']) and (can_body/can_range >= candle_strength)

def weak_bull_can(candle, candle_strength=0.3):
    eps = 1e-12
    can_range = max(eps, (candle['mid_h'] - candle['mid_l']))
    can_body = abs(candle['mid_o'] - candle['mid_c'])

    return (candle['mid_c'] > candle['mid_o']) and (can_body/can_range <= candle_strength)

def weak_bear_can(candle, candle_strength=0.3):
    eps = 1e-12
    can_range = max(eps, (candle['mid_h'] - candle['mid_l']))
    can_body = abs(candle['mid_o'] - candle['mid_c'])

    return (candle['mid_c'] < candle['mid_o']) and (can_body/can_range <= candle_strength)

def doji_can(candle, candle_strength=0.2):
    eps = 1e-12
    can_range = max(eps, (candle['mid_h'] - candle['mid_l']))
    can_body = abs(candle['mid_o'] - candle['mid_c'])

    return can_body/can_range <= candle_strength

def reversal_bull(rr=2):

    def trade(df):

        if len(df) < 4:
            return None
        
        candle_1 = df.iloc[-4]
        candle_2 = df.iloc[-3]
        candle_3 = df.iloc[-2]
        curr_can = df.iloc[-1]

        sma_140 = df['140sma']

        break_above_doji = candle_3['mid_c'] > candle_2['mid_h']

        below_sma = candle_3['mid_c'] < sma_140.iloc[-2]

        if strong_bear_can(candle_1) and doji_can(candle_2) and strong_bull_can(candle_3) and break_above_doji:
            entry = curr_can['mid_o']
            sl = candle_2['mid_l']
            r_val = entry - sl
            tp = entry + (r_val* rr)

            return 'buy', entry, sl, tp
    
    return trade

def reversal_bear(rr=2):

    def trade(df):

        if len(df) < 4:
            return None
        
        candle_1 = df.iloc[-4]
        candle_2 = df.iloc[-3]
        candle_3 = df.iloc[-2]
        curr_can = df.iloc[-1]

        sma140 = df['140sma']

        break_below_doji = candle_3['mid_c'] < candle_2['mid_l']

        above_sma = candle_3['mid_c'] > sma140.iloc[-2]

        if strong_bull_can(candle_1) and doji_can(candle_2) and strong_bear_can(candle_3) and break_below_doji:
            entry = curr_can['mid_o']
            sl = candle_2['mid_h']
            r_val = sl - entry
            tp = entry - (r_val* rr)

            return 'sell', entry, sl, tp
    
    return trade

def trade_engine(df, pair):
    
    rr_list = [2]
    trades = []
    fees = 0.05
    risk = -1

    df['140sma'] = df['mid_c'].rolling(window=140).mean()

    for r in rr_list:

        strats = {#'T_C_bull' : triple_consec_bull(rr=r),
                  #'T_C_bear' : triple_consec_bear(rr=r)
                  'reversal_bull' : reversal_bull(rr=r),
                  'reversal_bear' : reversal_bear(rr=r)
                  }
        
        positions = {name:None for name in strats}

        for i in range(len(df)):
            row = df.iloc[:i+1]
            curr_can = row.iloc[-1]
            ts = row['time']

            for name, strat in strats.items():
                pos = positions[name]

                if pos:

                    if pos['dir'] == 'buy':

                        tp_hit = curr_can['mid_h'] >= pos['tp']
                        sl_hit = curr_can['mid_l'] <= pos['sl']                            

                        if tp_hit and sl_hit:
                            trade_length = i - pos['entry_i']
                            res = risk - fees

                            trades.append({
                                'results' : res,
                                'entry' : pos['entry'],
                                'entry_time' : pos['entry_time'],
                                'sl' : pos['sl'],
                                'tp' : pos['tp'],
                                'dir' : pos['dir'],
                                'reason' : 'sl and tp on candle',
                                'rr' : r,
                                'pair' : pair,
                                'trade_length' : trade_length,
                                'strat' : name
                            }) 
                            positions[name] = None
                            continue

                        elif tp_hit:
                            trade_length = i - pos['entry_i']
                            res = r - fees

                            trades.append({
                                'results' : res,
                                'entry' : pos['entry'],
                                'entry_time' : pos['entry_time'],
                                'sl' : pos['sl'],
                                'tp' : pos['tp'],
                                'dir' : pos['dir'],
                                'reason' : 'tp',
                                'rr' : r,
                                'pair' : pair,
                                'trade_length' : trade_length,
                                'strat' : name
                            }) 
                            positions[name] = None
                            continue

                        elif sl_hit:
                            trade_length = i - pos['entry_i']
                            res = risk - fees

                            trades.append({
                                'results' : res,
                                'entry' : pos['entry'],
                                'entry_time' : pos['entry_time'],
                                'sl' : pos['sl'],
                                'tp' : pos['tp'],
                                'dir' : pos['dir'],
                                'reason' : 'sl',
                                'rr' : r,
                                'pair' : pair,
                                'trade_length' : trade_length,
                                'strat' : name
                            }) 
                            positions[name] = None
                            continue
                    
                    if pos['dir'] == 'sell':

                        tp_hit = curr_can['mid_l'] <= pos['tp']
                        sl_hit = curr_can['mid_h'] >= pos['sl']

                        if tp_hit and sl_hit:
                            trade_length = i - pos['entry_i']
                            res = risk - fees

                            trades.append({
                                'results' : res,
                                'entry' : pos['entry'],
                                'entry_time' : pos['entry_time'],
                                'sl' : pos['sl'],
                                'tp' : pos['tp'],
                                'dir' : pos['dir'],
                                'reason' : 'sl and tp on candle',
                                'rr' : r,
                                'pair' : pair,
                                'trade_length' : trade_length,
                                'strat' : name
                            }) 
                            positions[name] = None
                            continue

                        elif tp_hit:
                            trade_length = i - pos['entry_i']
                            res = r - fees

                            trades.append({
                                'results' : res,
                                'entry' : pos['entry'],
                                'entry_time' : pos['entry_time'],
                                'sl' : pos['sl'],
                                'tp' : pos['tp'],
                                'dir' : pos['dir'],
                                'reason' : 'tp',
                                'rr' : r,
                                'pair' : pair,
                                'trade_length' : trade_length,
                                'strat' : name
                            }) 
                            positions[name] = None
                            continue

                        elif sl_hit:
                            trade_length = i - pos['entry_i']
                            res = risk - fees

                            trades.append({
                                'results' : res,
                                'entry' : pos['entry'],
                                'entry_time' : pos['entry_time'],
                                'sl' : pos['sl'],
                                'tp' : pos['tp'],
                                'dir' : pos['dir'],
                                'reason' : 'sl',
                                'rr' : r,
                                'pair' : pair,
                                'trade_length' : trade_length,
                                'strat' : name
                            }) 
                            positions[name] = None
                            continue

                if not pos:

                    res = strat(row)
                    if res:
                        dir, entry, sl, tp = res
                        entry_time = ts.iloc[-1]

                        positions[name] = {
                            'dir' : dir,
                            'entry' : entry,
                            'sl': sl,
                            'tp' : tp,
                            'entry_time' : entry_time,
                            'entry_i' : i,
                        }
                        continue

    final_df = pd.DataFrame(trades)

    return final_df

def multi_pair(pairs, data_source):

    dfs = []
    
    for p in pairs:
        raw = data_source(p, 'H4')
        data = pd.read_pickle(raw)
        pair_df = pd.DataFrame(data)
        res_engine = trade_engine(pair_df, p)
        dfs.append(res_engine)

    dfs_tog = pd.concat(dfs)
    dfs_tog['wins'] = dfs_tog['results'] > 0 

    final_df = dfs_tog.groupby(['pair', 'rr'], as_index = False).agg(
        no_of_trades = ('results', 'count'),
        PNL = ('results', 'sum'),
        wins = ('wins', 'sum')
    )
    final_df['win_rate'] = (final_df['wins']/final_df['no_of_trades']) * 100


    return dfs_tog, final_df


def in_sample_analysis():

    all_trades, trades_sum = multi_pair(pair_list, utils.get_his_data_filename)

    all_trades.to_sql(f'{strategy_name}_trades_data' ,conn, if_exists='replace', index=False)
    trades_sum.to_sql(f'{strategy_name}_trades_sum', conn, if_exists='replace', index=False)

    positive_pairs = pd.read_sql(f'''
    SELECT * 
    FROM {strategy_name}_trades_sum
    WHERE PNL > 0 
    ORDER BY PNL DESC
                                        ''', conn)

    if len(positive_pairs) < 2:
        return None
    
    pos_pairs = positive_pairs['pair'].to_list()

    return pos_pairs


def out_of_sample_analysis(pos_pairs):

    OOS_trades, OOS_sum = multi_pair(pos_pairs, utils.get_out_of_sample_filename)

    OOS_trades.to_sql(f'{strategy_name}_OOS_trades', conn, if_exists='replace', index=False)
    OOS_sum.to_sql(f'{strategy_name}_OOS_sum', conn, if_exists='replace', index=False)

    positive_OOS_pairs = pd.read_sql(f'''
    SELECT * 
    FROM {strategy_name}_OOS_sum
    WHERE PNL > 0 
    ORDER BY PNL DESC
                                        ''', conn)
    
    if len(positive_OOS_pairs) < 2:
        return None
    
    pos_OOS_pairs = positive_OOS_pairs['pair'].to_list()

    return pos_OOS_pairs

def run():

    pos_insample_pairs = in_sample_analysis()

    if not pos_insample_pairs:
        print("No positive in-sample pairs found")
        conn.close()
        return

    print('IN-SAMPLE SIMULATION COMPLETE')

    pos_out_of_sample_pairs = out_of_sample_analysis(pos_insample_pairs)

    if not pos_out_of_sample_pairs:
        print("No positive out-of-sample pairs found")
        conn.close()
        return

    robust_df = pd.DataFrame({
    'pair': pos_out_of_sample_pairs
    })

    robust_df.to_sql('robust_pairs', conn, if_exists='replace', index=False)

    print('OUT-OF-SAMPLE SIMULATION COMPLETE')

    print(f'''
    Robust pairs found: 
    {pos_out_of_sample_pairs}

    These pairs were positive both in-sample and out-of-sample testing and are candidates for forward testing.
    ''')

    conn.close()
    print('DB CLOSED...')

if __name__ == '__main__':
    run()