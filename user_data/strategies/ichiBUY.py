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

class Common:
    can_short = False
    # Hyperopt parameters
    buy_trend_above_senkou_level = IntParameter(low=0, high=8, default=1, space='buy', optimize=True)
    buy_trend_bullish_level = IntParameter(low=0, high=8, default=6, space='buy', optimize=True)
    buy_fan_magnitude_shift_value = IntParameter(low=1, high=5, default=3, space='buy', optimize=True)
    buy_min_fan_magnitude_gain = DecimalParameter(low=1.001, high=1.01, default=1.002, decimals=3, space='buy', optimize=True)
    sell_trend_indicator_level = IntParameter(low=1, high=8, default=5, space='sell', optimize=True)

    minimal_roi = { "0": 0.03, "30": 0.035, "60": 0.04, "120": 0.045, "240": 0.5, "360": 0.45, "720": 0.04, "1440": 0.03, "2880": 0.025, "4320": 0.01 }
    timeframe = '15m'
    startup_candle_count = 108
    process_only_new_candles = False
    can_short = True
    trading_mode = 'futures'
    stoploss = -0.05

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
            }
        }
    }

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        heikinashi = qtpylib.heikinashi(dataframe)
        dataframe['open'] = heikinashi['open']
        dataframe['high'] = heikinashi['high']
        dataframe['low'] = heikinashi['low']
       
        dataframe['ha_open'] = heikinashi['open']
        dataframe['ha_close'] = heikinashi['close']
        dataframe['ha_high'] = heikinashi['high']
        dataframe['ha_low'] = heikinashi['low']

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
       
        dataframe['rsi_5m'] = ta.RSI(dataframe, timeperiod=9)
        dataframe['rsi_15m'] = ta.RSI(dataframe, timeperiod=14)
         
        dataframe['RSIscore'] = dataframe['rsi_15m'] #+ dataframe['rsi_1h'])
        
        eps = 1e-10  
        dataframe['BB_upper_15m'], dataframe['BB_middle_15m'], dataframe['BB_lower_15m'] = ta.BBANDS(  dataframe['close'], timeperiod=21, nbdevup=2.0, nbdevdn=2.0)
        bb_pos_15m =  ((dataframe['close'] - dataframe['BB_lower_15m']) / (dataframe['BB_upper_15m'] - dataframe['BB_lower_15m'] + eps))
        dataframe['bbw15'] = (dataframe['BB_upper_15m'] - dataframe['BB_lower_15m']) / dataframe['BB_middle_15m']
        bbw_min = dataframe['bbw15'].rolling(100).min()
        bbw_max = dataframe['bbw15'].rolling(100).max()
        dataframe['bbw_norm15'] = 100 * (dataframe['bbw15'] - bbw_min) / (bbw_max - bbw_min)
        dataframe['BB_score'] = (( bb_pos_15m ) ) * 100 #+ bb_pos_1h
        dataframe['RSI_BB'] = (dataframe['RSIscore'] + dataframe['BB_score']) / 2
        dataframe['RSI_BB'] = dataframe['RSI_BB'].fillna(0)  # or use ffill() if more appropriate
        dataframe['RSI_BB_SMA'] = dataframe['RSI_BB'].rolling(window=9).mean()
             
        dataframe['ema_3'] = ta.EMA(dataframe['close'], timeperiod=3)
        dataframe['ema_9'] = ta.EMA(dataframe['close'], timeperiod=9)
        dataframe['ema_21'] = ta.EMA(dataframe['close'], timeperiod=21)
        dataframe['ema_51'] = ta.EMA(dataframe['close'], timeperiod=51)
        dataframe['ema_101'] = ta.EMA(dataframe['close'], timeperiod=101)
        dataframe['ema_201'] = ta.EMA(dataframe['close'], timeperiod=201)
     
        # ATR for dynamic stop-loss and volatility filter
        dataframe['atr'] = ta.ATR(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=11)
        dataframe['atr_sma'] = dataframe['atr'].rolling(window=11).mean()
        dataframe['macd'], dataframe['macdsignal'], dataframe['macdhist'] = ta.MACD(dataframe['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        
        #dataframe['adxr'] = ta.ADXR(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=14)
        dataframe['adx'] = ta.ADX(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=11)
        dataframe['di_plus'] = ta.PLUS_DI(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=11)
        dataframe['di_minus'] = ta.MINUS_DI(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=11)

        # SuperTrend for RSI_BB
        st = supertrend(dataframe['high'], dataframe['low'], dataframe['close'], length=1, multiplier=2)
        dataframe['supertrend1'] = st['SUPERT_1_2.0']             
        dataframe['supertrend_dir1'] = st['SUPERTd_1_2.0']
        st = supertrend(dataframe['high'], dataframe['low'], dataframe['close'], length=10, multiplier=3)
        dataframe['supertrend10'] = st['SUPERT_10_3.0']             # Supertrend Line
        dataframe['supertrend_dir10'] = st['SUPERTd_10_3.0'] 
        st = supertrend(dataframe['high'], dataframe['low'], dataframe['close'], length=7, multiplier=2)
        dataframe['supertrend'] = st['SUPERT_7_2.0']             # Supertrend Line
        dataframe['supertrend_direction'] = st['SUPERTd_7_2.0']  # Supertrend Direction (+1/-1)

        return dataframe

class ichiBUY(Common, IStrategy):

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return Common.populate_indicators(self, dataframe, metadata)
   
    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        conditions = []

       # conditions.append(dataframe['ema_3'] > dataframe['ema_201'])  # EMA101 > EMA201
        #conditions.append(dataframe['supertrend_direction'] == 1) 
       # conditions.append(dataframe['supertrend_dir10'] == 1)
        #conditions.append(dataframe['supertrend_dir1'] == 1) 
       # conditions.append(dataframe['rsi'] < 81)
        conditions.append(dataframe['adx'] > 20)
       # conditions.append(dataframe['rsi_5m'] <90)
        conditions.append(dataframe['RSI_BB_SMA'] < 90)
       #  conditions.append(dataframe['bbw_norm15'] < 80)
        conditions.append(dataframe['macdhist'] > 0)
        conditions.append(dataframe['macd'] > dataframe['macdsignal'])
        #conditions.append(dataframe['ha_close'] > dataframe['ha_open']) 
        # Trending market
        if self.buy_trend_above_senkou_level.value >= 1:
            conditions.append(dataframe['trend_close_5m'] > dataframe['senkou_a'])
            conditions.append(dataframe['trend_close_5m'] > dataframe['senkou_b'])

        if self.buy_trend_above_senkou_level.value >= 2:
            conditions.append(dataframe['trend_close_15m'] > dataframe['senkou_a'])
            conditions.append(dataframe['trend_close_15m'] > dataframe['senkou_b'])

        if self.buy_trend_above_senkou_level.value >= 3:
            conditions.append(dataframe['trend_close_30m'] > dataframe['senkou_a'])
            conditions.append(dataframe['trend_close_30m'] > dataframe['senkou_b'])

        if self.buy_trend_above_senkou_level.value >= 4:
            conditions.append(dataframe['trend_close_1h'] > dataframe['senkou_a'])
            conditions.append(dataframe['trend_close_1h'] > dataframe['senkou_b'])

        if self.buy_trend_above_senkou_level.value >= 5:
            conditions.append(dataframe['trend_close_2h'] > dataframe['senkou_a'])
            conditions.append(dataframe['trend_close_2h'] > dataframe['senkou_b'])

        if self.buy_trend_above_senkou_level.value >= 6:
            conditions.append(dataframe['trend_close_4h'] > dataframe['senkou_a'])
            conditions.append(dataframe['trend_close_4h'] > dataframe['senkou_b'])

        if self.buy_trend_above_senkou_level.value >= 7:
            conditions.append(dataframe['trend_close_6h'] > dataframe['senkou_a'])
            conditions.append(dataframe['trend_close_6h'] > dataframe['senkou_b'])

        if self.buy_trend_above_senkou_level.value >= 8:
            conditions.append(dataframe['trend_close_8h'] > dataframe['senkou_a'])
            conditions.append(dataframe['trend_close_8h'] > dataframe['senkou_b'])

        # Trends bullish
        if self.buy_trend_bullish_level.value >= 1:
            conditions.append(dataframe['trend_close_5m'] > dataframe['trend_open_5m'])

        if self.buy_trend_bullish_level.value >= 2:
            conditions.append(dataframe['trend_close_15m'] > dataframe['trend_open_15m'])

        if self.buy_trend_bullish_level.value >= 3:
            conditions.append(dataframe['trend_close_30m'] > dataframe['trend_open_30m'])

        if self.buy_trend_bullish_level.value >= 4:
            conditions.append(dataframe['trend_close_1h'] > dataframe['trend_open_1h'])

        if self.buy_trend_bullish_level.value >= 5:
            conditions.append(dataframe['trend_close_2h'] > dataframe['trend_open_2h'])

        if self.buy_trend_bullish_level.value >= 6:
            conditions.append(dataframe['trend_close_4h'] > dataframe['trend_open_4h'])

        if self.buy_trend_bullish_level.value >= 7:
            conditions.append(dataframe['trend_close_6h'] > dataframe['trend_open_6h'])

        if self.buy_trend_bullish_level.value >= 8:
            conditions.append(dataframe['trend_close_8h'] > dataframe['trend_open_8h'])

        # Trends magnitude
        conditions.append(dataframe['fan_magnitude_gain'] >= self.buy_min_fan_magnitude_gain.value)
        conditions.append(dataframe['fan_magnitude'] > 1)

        for x in range(self.buy_fan_magnitude_shift_value.value):
            conditions.append(dataframe['fan_magnitude'].shift(x+1) < dataframe['fan_magnitude'])

        if conditions:
            dataframe.loc[
                reduce(lambda x, y: x & y, conditions),
                'enter_long'] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        trend_indicators = {
            1: 'trend_close_5m',
            2: 'trend_close_15m',
            3: 'trend_close_30m',
            4: 'trend_close_1h',
            5: 'trend_close_2h',
            6: 'trend_close_4h',
            7: 'trend_close_6h',
            8: 'trend_close_8h'
        }
        '''conditions = []
        sell_indicator = trend_indicators.get(self.sell_trend_indicator_level.value, 'trend_close_2h')
        conditions.append(qtpylib.crossed_below(dataframe['trend_close_5m'], dataframe[sell_indicator]))
        if conditions:
            dataframe.loc[reduce(lambda x, y: x & y, conditions),  'exit_long'] = 1
        return dataframe'''
        #dataframe['exit_long'] = 0
        sell_indicator = trend_indicators.get(self.sell_trend_indicator_level.value, 'trend_close_2h')

        dataframe.loc[((qtpylib.crossed_below(dataframe['trend_close_5m'], dataframe[sell_indicator]))
                     #   & (dataframe['supertrend_dir10'] == -1)
                     ),'exit_long'] = 1
        
        return dataframe









class ichiSELL(Common, IStrategy):
    can_short = True
    trading_mode = 'futures'
    stoploss = -0.03
    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return Common.populate_indicators(self, dataframe, metadata)

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        conditions = []
       # conditions.append(dataframe['ema_3'] > dataframe['ema_201'])  # EMA101 > EMA201
        conditions.append(dataframe['supertrend_direction'] == -1) 
        conditions.append(dataframe['supertrend_dir10'] == -1)
       # conditions.append(dataframe['supertrend_dir1'] == -1) 
        conditions.append(dataframe['adx'] > 20)
       # conditions.append(dataframe['rsi_5m'] <90)
        conditions.append(dataframe['RSI_BB_SMA'] < 40)
       #  conditions.append(dataframe['bbw_norm15'] < 80)
        conditions.append(dataframe['macdhist'] < 0)
        conditions.append(dataframe['macd'] <  dataframe['macdsignal'])
        conditions.append(dataframe['ha_close'] < dataframe['ha_open']) #bullish sentiment but gives results here

       # conditions.append(dataframe['fan_magnitude_gain'] <= -self.buy_min_fan_magnitude_gain.value)
        conditions.append(dataframe['fan_magnitude'] < 1.005)
        for x in range(self.buy_fan_magnitude_shift_value.value):
            conditions.append(dataframe['fan_magnitude'].shift(x+1) > dataframe['fan_magnitude'])

        if conditions:
            for idx, cond in enumerate(conditions):
                print(f"Condition {idx}: {cond.sum()} / {len(cond)} true")
            dataframe.loc[
                reduce(lambda x, y: x & y, conditions),
                'enter_short'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        trend_indicators = {
            1: 'trend_close_5m',
            2: 'trend_close_15m',
            3: 'trend_close_30m',
            4: 'trend_close_1h',
            5: 'trend_close_2h',
            6: 'trend_close_4h',
            7: 'trend_close_6h',
            8: 'trend_close_8h'
        }
        sell_indicator = trend_indicators.get(self.sell_trend_indicator_level.value, 'trend_close_2h')

        dataframe.loc[( 
           # (qtpylib.crossed_above(dataframe['trend_close_5m'], dataframe[sell_indicator]))
             ((dataframe['close'] > dataframe['senkou_a']) | (dataframe['close'] > dataframe['senkou_b']))
            #| (dataframe['supertrend_dir10'] == -1)
                     ),'exit_short'] = 1
        
        return dataframe
        #current_price = dataframe['close'].iloc[-1]
        dataframe.loc[(
                  #(dataframe['supertrend_dir10'] == 1) 
                   ((dataframe['close'] > dataframe['senkou_a']) | (dataframe['close'] > dataframe['senkou_b']))
                  #| (dataframe['RSI_BB_SMA'] > 90)
                 # | ( dataframe['ha_close'] > dataframe['ha_open'])
             #   | (dataframe['RSI_BB'] <50)
               # | (dataframe['adx'] < 15)
              #  & (current_price > dataframe['ema_21'] )
              #  & (current_price > dataframe['ema_201'] )
                ),'exit_short'] = 1
        return dataframe
