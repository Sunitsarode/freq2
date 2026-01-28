from freqtrade.strategy import IStrategy
from pandas import DataFrame
import talib.abstract as ta
import numpy as np

class EmaCrossoverStrategy(IStrategy):
    # Strategy parameters
    timeframe = '3m'
    startup_candle_count: int = 20  # Ensures enough data for EMA calculations

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # Calculate EMA3 and EMA11
        dataframe['ema3'] = ta.EMA(dataframe['close'], timeperiod=3)
        dataframe['ema11'] = ta.EMA(dataframe['close'], timeperiod=11)

        # Calculate previous EMA values for crossover detection
        dataframe['ema3_prev'] = dataframe['ema3'].shift(1)
        dataframe['ema11_prev'] = dataframe['ema11'].shift(1)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # Initialize enter_long column
        dataframe['enter_long'] = 0

        # Calculate score
        dataframe['score'] = 0

        # EMA crossover up
        crossover_up = (dataframe['ema3_prev'] < dataframe['ema11_prev']) & (dataframe['ema3'] > dataframe['ema11'])
        dataframe.loc[crossover_up, 'score'] += 20

        # EMA3 above EMA11
        ema_above = dataframe['ema3'] > dataframe['ema11']
        dataframe.loc[ema_above, 'score'] += 10

        # Generate buy signal
        dataframe.loc[dataframe['score'] >= 20, 'enter_long'] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # Initialize exit_long column
        dataframe['exit_long'] = 0

        # Calculate score
        dataframe['score'] = 0

        # EMA crossover down
        crossover_down = (dataframe['ema3_prev'] > dataframe['ema11_prev']) & (dataframe['ema3'] < dataframe['ema11'])
        dataframe.loc[crossover_down, 'score'] -= 20

        # EMA3 below EMA11
        ema_below = dataframe['ema3'] < dataframe['ema11']
        dataframe.loc[ema_below, 'score'] -= 10

        # Generate sell signal
        dataframe.loc[dataframe['score'] <= -20, 'exit_long'] = 1

        return dataframe
