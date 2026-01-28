from freqtrade.strategy import IStrategy
import talib.abstract as ta
import pandas as pd

class EMA_ADXStrategy(IStrategy):
    #timeframe = '5m'
    minimal_roi = {"0": 0.01}
    stoploss = -0.02
    trailing_stop = True
    trailing_stop_positive = 0.01
    trailing_stop_positive_offset = 0.015
    trailing_only_offset_is_reached = True
    startup_candle_count: int = 30

    def populate_indicators(self, dataframe: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        dataframe['ema3'] = ta.EMA(dataframe, timeperiod=9)
        dataframe['ema9'] = ta.EMA(dataframe, timeperiod=21)
        dataframe['adx'] = ta.ADX(dataframe)

        return dataframe

    def populate_entry_trend(self, dataframe: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        dataframe.loc[
            (dataframe['ema3'] > dataframe['ema9']) &
            (dataframe['ema3'].shift(1) <= dataframe['ema9'].shift(1)),
            'enter_long'
        ] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        dataframe.loc[
            (dataframe['ema3'] < dataframe['ema9']) &
            (dataframe['ema3'].shift(1) >= dataframe['ema9'].shift(1)),
            'exit_long'
        ] = 1

        return dataframe
