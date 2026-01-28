from freqtrade.strategy.interface import IStrategy
from freqtrade.strategy import IntParameter, DecimalParameter
from pandas import DataFrame
import talib.abstract as ta
import freqtrade.vendor.qtpylib.indicators as qtpylib
import pandas as pd
pd.options.mode.chained_assignment = None
import technical.indicators as ftt
from functools import reduce
from datetime import datetime, timedelta
from freqtrade.strategy import merge_informative_pair
import numpy as np
from freqtrade.strategy import stoploss_from_open
from pandas_ta import supertrend
class ichiV3(IStrategy):
    # Hyperopt parameters
    buy_trend_above_senkou_level = IntParameter(low=0, high=8, default=1, space='buy', optimize=True)
    buy_trend_bullish_level = IntParameter(low=0, high=8, default=6, space='buy', optimize=True)
    buy_fan_magnitude_shift_value = IntParameter(low=1, high=5, default=3, space='buy', optimize=True)
    buy_min_fan_magnitude_gain = DecimalParameter(low=1.001, high=1.01, default=1.002, decimals=3, space='buy', optimize=True)
    sell_trend_indicator_level = IntParameter(low=1, high=8, default=5, space='sell', optimize=True)

    minimal_roi = { "0": 0.059, "10": 0.037, "41": 0.012, "114": 0    }
    stoploss = -0.02
    timeframe = '15m'
    can_short = False
    startup_candle_count = 96
    process_only_new_candles = False

    trailing_stop = True
    trailing_stop_positive = 0.002
    trailing_stop_positive_offset = 0.025
    trailing_only_offset_is_reached = True

    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False

    plot_config = {
        'main_plot': {
            'senkou_a': {
                'color': 'green',
                'fill_to': 'senkou_b',
                'fill_label': 'Ichimoku Cloud',
                'fill_color': 'rgba(255,76,46,0.2)',
            },
            'senkou_b': {},
            'supertrend_up': {'color': 'green', 'linewidth': 2},
            'supertrend_down': {'color': 'red', 'linewidth': 2},
            'trend_close_5m': {'color': '#FF5733'},
            'trend_close_15m': {'color': '#FF8333'},
            'trend_close_30m': {'color': '#FFB533'},
            'trend_close_1h': {'color': '#FFE633'},
            'trend_close_2h': {'color': '#E3FF33'},
            'trend_close_4h': {'color': '#C4FF33'},
            'trend_close_6h': {'color': '#61FF33'},
            'trend_close_8h': {'color': '#33FF7D'}
        },
        'subplots': {
            'fan_magnitude': {
                'fan_magnitude': {}
            },
            'fan_magnitude_gain': {
                'fan_magnitude_gain': {}
            },
            'RSI': {'rsi': {}}
        }
    }

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        heikinashi = qtpylib.heikinashi(dataframe)
        dataframe['open'] = heikinashi['open']
        dataframe['high'] = heikinashi['high']
        dataframe['low'] = heikinashi['low']

        dataframe['trend_close_5m'] = dataframe['close']
        dataframe['trend_close_15m'] = ta.EMA(dataframe['close'], timeperiod=3)
        dataframe['trend_close_30m'] = ta.EMA(dataframe['close'], timeperiod=6)
        dataframe['trend_close_1h'] = ta.EMA(dataframe['close'], timeperiod=12)
        dataframe['trend_close_2h'] = ta.EMA(dataframe['close'], timeperiod=24)
        dataframe['trend_close_4h'] = ta.EMA(dataframe['close'], timeperiod=48)
        dataframe['trend_close_6h'] = ta.EMA(dataframe['close'], timeperiod=72)
        dataframe['trend_close_8h'] = ta.EMA(dataframe['close'], timeperiod=96)

        dataframe['trend_open_5m'] = dataframe['open']
        dataframe['trend_open_15m'] = ta.EMA(dataframe['open'], timeperiod=3)
        dataframe['trend_open_30m'] = ta.EMA(dataframe['open'], timeperiod=6)
        dataframe['trend_open_1h'] = ta.EMA(dataframe['open'], timeperiod=12)
        dataframe['trend_open_2h'] = ta.EMA(dataframe['open'], timeperiod=24)
        dataframe['trend_open_4h'] = ta.EMA(dataframe['open'], timeperiod=48)
        dataframe['trend_open_6h'] = ta.EMA(dataframe['open'], timeperiod=72)
        dataframe['trend_open_8h'] = ta.EMA(dataframe['open'], timeperiod=96)

        dataframe['fan_magnitude'] = (dataframe['trend_close_1h'] / dataframe['trend_close_8h'])
        dataframe['fan_magnitude_gain'] = dataframe['fan_magnitude'] / dataframe['fan_magnitude'].shift(1)

        ichimoku = ftt.ichimoku(dataframe, conversion_line_period=20, base_line_periods=60, laggin_span=120, displacement=30)
        dataframe['senkou_a'] = ichimoku['senkou_span_a']
        dataframe['senkou_b'] = ichimoku['senkou_span_b']
        dataframe['leading_senkou_span_a'] = ichimoku['leading_senkou_span_a']
        dataframe['leading_senkou_span_b'] = ichimoku['leading_senkou_span_b']
        dataframe['cloud_green'] = ichimoku['cloud_green']
        dataframe['cloud_red'] = ichimoku['cloud_red']

        # RSI for oversold condition
        dataframe['rsi'] = ta.RSI(dataframe, timeperiod=14)

        # ATR for dynamic stop-loss and volatility filter
        dataframe['atr'] = ta.ATR(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=14)
        dataframe['atr_sma'] = dataframe['atr'].rolling(window=20).mean()

        # SuperTrend for TrendScore
        st = supertrend(dataframe['high'], dataframe['low'], dataframe['close'], length=7, multiplier=2)
        dataframe['supertrend'] = st['SUPERT_7_2.0']             # Supertrend Line
        dataframe['supertrend_direction'] = st['SUPERTd_7_2.0']  # Supertrend Direction (+1/-1)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        long_conditions = []
        short_conditions = []
        
        long_conditions.append(dataframe['supertrend_direction'] == 1)
        long_conditions.append(dataframe['rsi'] < 81)
        long_conditions.append(dataframe['atr'] > dataframe['atr_sma'])
        
        for i in range(1, self.buy_trend_above_senkou_level.value + 1):
            trend_indicator = {1: '5m', 2: '15m', 3: '30m', 4: '1h', 5: '2h', 6: '4h', 7: '6h', 8: '8h'}.get(i)
            if trend_indicator:
                long_conditions.append(dataframe[f'trend_close_{trend_indicator}'] > dataframe['senkou_a'])
                long_conditions.append(dataframe[f'trend_close_{trend_indicator}'] > dataframe['senkou_b'])
        
        for i in range(1, self.buy_trend_bullish_level.value + 1):
            trend_indicator = {1: '5m', 2: '15m', 3: '30m', 4: '1h', 5: '2h', 6: '4h', 7: '6h', 8: '8h'}.get(i)
            if trend_indicator:
                long_conditions.append(dataframe[f'trend_close_{trend_indicator}'] > dataframe[f'trend_open_{trend_indicator}'])
        
        long_conditions.append(dataframe['fan_magnitude_gain'] >= self.buy_min_fan_magnitude_gain.value)
        long_conditions.append(dataframe['fan_magnitude'] > 1)
        for x in range(self.buy_fan_magnitude_shift_value.value):
            long_conditions.append(dataframe['fan_magnitude'].shift(x+1) < dataframe['fan_magnitude'])

        if long_conditions:
            dataframe.loc[reduce(lambda x, y: x & y, long_conditions), 'enter_long'] = 1
       
        short_conditions.append(dataframe['supertrend_direction'] == -1)
        short_conditions.append(dataframe['rsi'] > 11)
        short_conditions.append(dataframe['atr'] > dataframe['atr_sma'])

        for i in range(1, self.buy_trend_above_senkou_level.value + 1):
            trend_indicator = {1: '5m', 2: '15m', 3: '30m', 4: '1h', 5: '2h', 6: '4h', 7: '6h', 8: '8h'}.get(i)
            if trend_indicator:
                short_conditions.append(dataframe[f'trend_close_{trend_indicator}'] < dataframe['senkou_a'])
                short_conditions.append(dataframe[f'trend_close_{trend_indicator}'] < dataframe['senkou_b'])
        
        for i in range(1, self.buy_trend_bullish_level.value + 1):
            trend_indicator = {1: '5m', 2: '15m', 3: '30m', 4: '1h', 5: '2h', 6: '4h', 7: '6h', 8: '8h'}.get(i)
            if trend_indicator:
                short_conditions.append(dataframe[f'trend_close_{trend_indicator}'] < dataframe[f'trend_open_{trend_indicator}'])

        short_conditions.append(dataframe['fan_magnitude'] < 1)

        if short_conditions:
            dataframe.loc[reduce(lambda x, y: x & y, short_conditions), 'enter_short'] = 1
        
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        trend_indicators = {
            1: 'trend_close_5m', 2: 'trend_close_15m', 3: 'trend_close_30m', 
            4: 'trend_close_1h', 5: 'trend_close_2h', 6: 'trend_close_4h', 
            7: 'trend_close_6h', 8: 'trend_close_8h'
        }
        sell_indicator = trend_indicators.get(self.sell_trend_indicator_level.value, 'trend_close_2h')
        
        long_exit_conditions = []
        short_exit_conditions = []

        long_exit_conditions.append(qtpylib.crossed_below(dataframe['trend_close_5m'], dataframe[sell_indicator]))
       # long_exit_conditions.append(qtpylib.crossed_below(dataframe['close'], dataframe['supertrend']))

        if long_exit_conditions:
            dataframe.loc[reduce(lambda x, y: x | y, long_exit_conditions), 'exit_long'] = 1
        
        short_exit_conditions.append(qtpylib.crossed_above(dataframe['trend_close_5m'], dataframe[sell_indicator]))
        short_exit_conditions.append(qtpylib.crossed_above(dataframe['close'], dataframe['supertrend']))
        
        if short_exit_conditions:
            dataframe.loc[reduce(lambda x, y: x | y, short_exit_conditions), 'exit_short'] = 1
        
        return dataframe