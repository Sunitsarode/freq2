from freqtrade.strategy import IStrategy
from pandas import DataFrame
from pandas_ta import rsi as ta

class ShortTest(IStrategy):
    can_short = True

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['rsi'] = ta.RSI(dataframe, timeperiod=14)
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['enter_long'] = 0
        dataframe['enter_short'] = 0
        if(dataframe['rsi'] < 30):
            dataframe.loc[dataframe['close'] > 0, 'enter_long'] = 1
        if(dataframe['rsi'] > 70):
            dataframe.loc[dataframe['close'] < 0, 'enter_short'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['exit_long'] = 0
        dataframe['exit_short'] = 0
        return dataframe
