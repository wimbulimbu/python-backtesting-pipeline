import pandas as pd
import datetime as dt

from instrument import Instrument
import utils
from oanda_api import Oanda_Api

INCREMENTS= {
    #'M5' : 5,
    #'H1' : 60,
    'H4' : 240,
    #'D' : 1440
}

def stock_names(instrument_file):
    df = pd.read_pickle(instrument_file)
    cfd_df = df[df['type'] == 'CFD']

    display_names = cfd_df['name'].to_list()

    return display_names


def create_file(pair, granularity, api):
    candle_count = 2000
    time_step = INCREMENTS[granularity] * candle_count

    end_date = utils.get_utc_dt_from_string('2020-09-01 00:00:00')
    date_from = utils.get_utc_dt_from_string('2015-09-01 00:00:00')
    # in sample '2020-09-01 00:00:00' - '2025-09-01 23:59:59'
    # out of sample '2015-09-01 00:00:00' - '2020-09-01 00:00:00'
    candles_dfs = []
    
    date_to = date_from
    while date_to < end_date:
        date_to = date_from + dt.timedelta(minutes=time_step)
        if date_to > end_date:
            date_to = end_date
            
        code, df = api.fetch_candles(pair,
                granularity = granularity,
                date_from=date_from,
                date_to=date_to,
                as_df = True)
        
        if df is not None and df.empty == False:
            candles_dfs.append(df)
        elif code != 200:
            print('ERROR', pair, granularity, date_from, date_to)
            break
        date_from = date_to

    final_df = pd.concat(candles_dfs)
    final_df.drop_duplicates(subset='time', inplace=True)
    final_df.sort_values(by = 'time', inplace=True)
    final_df.to_pickle(utils.get_his_data_filename(pair, granularity))
    print(f'{pair} {granularity} {final_df.iloc[0].time} {final_df.iloc[-1].time}')

def run_collection():
    pair_list = ['EUR_USD', 'GBP_USD', 'EUR_JPY', 'USD_JPY', 'AUD_USD', 'USD_CHF',
                                            'GBP_JPY', 'USD_CAD', 'EUR_GBP', 'EUR_CHF', 'AUD_JPY', 'NZD_USD', 'CHF_JPY', 'EUR_AUD', 'CAD_JPY', 'GBP_AUD', 
                                            'EUR_CAD', 'AUD_CAD', 'GBP_CAD', 'AUD_NZD', 'NZD_JPY', 'AUD_CHF', 'GBP_NZD', 'EUR_NZD', 'CAD_CHF', 'NZD_CAD', 'NZD_CHF', 
                                            'GBP_CHF']
    

    api = Oanda_Api()
    for g in INCREMENTS.keys():
        #for i in Instrument.get_pairs_from_String(pair_list):
        for i in pair_list:
            create_file(i, g, api)

if __name__ == '__main__':
    run_collection()