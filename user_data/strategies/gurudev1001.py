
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

class commonparameters :
 # Hyperopt parameters
    buy_trend_above_senkou_level = IntParameter(low=0, high=8, default=1, space='buy', optimize=True)
    buy_trend_bullish_level = IntParameter(low=0, high=8, default=6, space='buy', optimize=True)
    buy_fan_magnitude_shift_value = IntParameter(low=1, high=5, default=3, space='buy', optimize=True)
    buy_min_fan_magnitude_gain = DecimalParameter(low=1.001, high=1.01, default=1.002, decimals=3, space='buy', optimize=True)
    sell_trend_indicator_level = IntParameter(low=1, high=8, default=5, space='sell', optimize=True)

   # minimal_roi = { "0": 0.059, "10": 0.037, "41": 0.012, "114": 0    }
    minimal_roi = {"0": 0.04}
    stoploss = -0.02
    timeframe = '15m'
    can_short = True
    startup_candle_count: int = 192
    order_types = { 'entry': 'limit', 'exit': 'limit', 'stoploss': 'market', 'stoploss_on_exchange': False    }
    leverage = 10
    position_stacking = True  # Allow concurrent positions per pair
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
            'BB_upper_15m':{'color':'green'},
            'BB_lower_15m':{'color':'red'},
            'ema_3':{'color': 'blue'},
            'ema_9': {'color': "#01920BA3"},
            'ema_21': {'color': '#FF8333'},
            'ema_51': {'color': "#F708FF"},
            'ema_101': {'color': '#FFDB33'},
            'ema_201': {'color': "#FF0000B5"},
            'supertrend': {'color': 'orange'},

        },
        'subplots': {
            'fan_magnitude': {'fan_magnitude': {}},
            'RSI_BB': { 'RSI_BB': {'color': 'purple'}}
        }
    }

    def populate_indicators_super(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
    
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

        # RSI Score
        dataframe['rsi_5m'] = ta.RSI(dataframe, timeperiod=3)
        dataframe['rsi_15m'] = ta.RSI(dataframe, timeperiod=9)
        dataframe['rsi_1h'] = ta.RSI(dataframe, timeperiod=36)
         # Normalize RSI score to a range of 0 to 100
        dataframe['RSIscore'] = (dataframe['rsi_5m'] + dataframe['rsi_15m'] + dataframe['rsi_1h']) / 3

         # Calculate Bollinger Bands
        eps = 1e-10  
        dataframe['BB_upper_5m'], _, dataframe['BB_lower_5m'] = ta.BBANDS(dataframe['close'], timeperiod=7, nbdevup=2.0, nbdevdn=2.0)
        dataframe['BB_upper_15m'], _, dataframe['BB_lower_15m'] = ta.BBANDS(dataframe['close'], timeperiod=21, nbdevup=2.0, nbdevdn=2.0)
        dataframe['BB_upper_1h'], _, dataframe['BB_lower_1h'] = ta.BBANDS(dataframe['close'], timeperiod=81, nbdevup=2.0, nbdevdn=2.0)

        # Inverted Bollinger position (lower = more bullish, higher = more bearish)
        bb_pos_5m = ((dataframe['close'] - dataframe['BB_lower_5m']) / (dataframe['BB_upper_5m'] - dataframe['BB_lower_5m'] + eps))
        bb_pos_15m =  ((dataframe['close'] - dataframe['BB_lower_15m']) / (dataframe['BB_upper_15m'] - dataframe['BB_lower_15m'] + eps))
        bb_pos_1h =  ((dataframe['close'] - dataframe['BB_lower_1h']) / (dataframe['BB_upper_1h'] - dataframe['BB_lower_1h'] + eps))

        # Average and scale to 0–100 
        dataframe['BB_score'] = ((bb_pos_5m + bb_pos_15m + bb_pos_1h) / 3) * 100

        dataframe['volatility_5m'] = (dataframe['BB_upper_5m'] - dataframe['BB_lower_5m']) / (dataframe['close'] + eps) * 100
      #  dataframe['volatility_15m'] = (dataframe['BB_upper_15m'] - dataframe['BB_lower_15m']) / (dataframe['close'] + eps) * 100
     #   dataframe['volatility_1h'] = (dataframe['BB_upper_1h'] - dataframe['BB_lower_1h']) / (dataframe['close'] + eps) * 100
        dataframe['volatility_avg'] = dataframe['volatility_5m']# (dataframe['volatility_5m'] + dataframe['volatility_15m'] + dataframe['volatility_1h']) / 3
        #(dataframe['volatility_avg'] > 1.5) & (dataframe['volatility_avg'] < 25)
        dataframe['RSI_BB'] = (dataframe['RSIscore'] + dataframe['BB_score']) / 2

        dataframe['ema_3'] = ta.EMA(dataframe['close'], timeperiod=3)
        dataframe['ema_9'] = ta.EMA(dataframe['close'], timeperiod=9)
        dataframe['ema_21'] = ta.EMA(dataframe['close'], timeperiod=21)
        dataframe['ema_51'] = ta.EMA(dataframe['close'], timeperiod=51)
        dataframe['ema_101'] = ta.EMA(dataframe['close'], timeperiod=101)
        dataframe['ema_201'] = ta.EMA(dataframe['close'], timeperiod=201)
     
        # ATR for dynamic stop-loss and volatility filter
        dataframe['atr'] = ta.ATR(dataframe['high'], dataframe['low'], dataframe['close'], timeperiod=14)
        dataframe['atr_sma'] = dataframe['atr'].rolling(window=20).mean()

        # SuperTrend for RSI_BB
        st = supertrend(dataframe['high'], dataframe['low'], dataframe['close'], length=7, multiplier=2)
        dataframe['supertrend'] = st['SUPERT_7_2.0']             # Supertrend Line
        dataframe['supertrend_direction'] = st['SUPERTd_7_2.0']  # Supertrend Direction (+1/-1)
        dataframe['supertrend_up'] = dataframe['supertrend_direction'] == 1
        dataframe['supertrend_down'] = dataframe['supertrend_direction'] == -1
       
        dataframe['macd'], dataframe['macdsignal'], dataframe['macdhist'] = ta.MACD(dataframe['close'], fastperiod=12, slowperiod=26, signalperiod=9)
        
        return dataframe
    def custom_stoploss(self, pair: str, trade: 'Trade', current_time, current_rate: float, current_profit: float, **kwargs) -> float:
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        last_row = dataframe.iloc[-1]
        stoploss = - (last_row['atr'] * 2 / current_rate)  # Dynamic 2x ATR stop-loss
        return max(stoploss, -0.10)


class gurudev1006(commonparameters, IStrategy):  # commonparameters first
    can_short = True
    trading_mode = 'futures'
    stoploss = -0.01
   
    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return commonparameters.populate_indicators_super(self, dataframe, metadata)

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        current_price = dataframe['close'].iloc[-1]
        '''dataframe.loc[(
                  (dataframe['supertrend_direction'] == 1) 
                & (dataframe['atr'] > dataframe['atr_sma'])
                & (dataframe['RSI_BB'] <70)
                & (current_price > dataframe['ema_21'] )
                & (current_price > dataframe['ema_201'] )
                & (dataframe['fan_magnitude'] < 1.01)
                ),'enter_long'] = 1 '''
        
        dataframe.loc[(
                  (dataframe['supertrend_direction'] == -1) 
               # & (dataframe['atr'] < dataframe['atr_sma'])
                & (dataframe['RSI_BB'] >70)
                #& (current_price < dataframe['ema_21'] )
                #& (current_price < dataframe['ema_201'] )
                & (dataframe['fan_magnitude'] > 1.01)
                ),'enter_short'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        
        current_price = dataframe['close'].iloc[-1]
        '''dataframe.loc[(
                  (dataframe['supertrend_direction'] == -1) 
                & (dataframe['RSI_BB'] >60)
                & (current_price < dataframe['ema_21'] )
                & (current_price < dataframe['ema_201'] )
                ),'exit_long'] = 1'''
        dataframe.loc[(
                  (dataframe['supertrend_direction'] == 1) 
              #  & (dataframe['RSI_BB'] <60)
              #  & (current_price > dataframe['ema_21'] )
              #  & (current_price > dataframe['ema_201'] )
                ),'exit_short'] = 1
        return dataframe
