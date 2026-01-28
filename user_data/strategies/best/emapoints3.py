from freqtrade.strategy import IStrategy
from pandas import DataFrame
import talib.abstract as ta

class EmaCrossAbove101Strategy(IStrategy):
    timeframe = '3m'
    startup_candle_count: int = 105

    # Trailing stoploss settings
    stoploss = -0.15
   # trailing_stop = True
   # trailing_stop_positive = 0.01
    #trailing_stop_positive_offset = 0.015
   # trailing_only_offset_is_reached = True
#
    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['ema3'] = ta.EMA(dataframe['close'], timeperiod=9)
        dataframe['ema11'] = ta.EMA(dataframe['close'], timeperiod=21)
        dataframe['ema101'] = ta.EMA(dataframe['close'], timeperiod=31)

        dataframe['ema3_prev'] = dataframe['ema3'].shift(1)
        dataframe['ema11_prev'] = dataframe['ema11'].shift(1)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['enter_long'] = 0

        crossover_up = (
            (dataframe['ema3_prev'] < dataframe['ema11_prev']) &
            (dataframe['ema3'] > dataframe['ema11']) &
            (dataframe['ema3'] > dataframe['ema101']) &
            (dataframe['close'] > dataframe['ema101'])
        )

        dataframe.loc[crossover_up, 'enter_long'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['exit_long'] = 0

        crossover_down = (
            (dataframe['ema3_prev'] > dataframe['ema11_prev']) &
            (dataframe['ema3'] < dataframe['ema11']) &
            (dataframe['ema3'] < dataframe['ema101']) &
            (dataframe['close'] < dataframe['ema101'])
        )

        dataframe.loc[crossover_down, 'exit_long'] = 1
        return dataframe
