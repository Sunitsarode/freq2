# --- Do not remove these libs ---
from freqtrade.strategy import IStrategy
from freqtrade.strategy import IntParameter
from pandas import DataFrame
import talib.abstract as ta

class SimplifiedMomentum(IStrategy):
    """
    A minimal momentum strategy inspired by Simple and MACD strategies.
    Uses MACD and RSI for entries/exits with trailing stops.
    Optimized for 3m timeframe and high trade frequency.
    """
    INTERFACE_VERSION: int = 3

    # Minimal ROI
    minimal_roi = {
        "0": 0.01,
        "30": 0.007,
        "60": 0.005
    }

    # Stoploss
    stoploss = -0.05

    # Trailing stop
    trailing_stop = True
    trailing_stop_positive = 0.005
    trailing_stop_positive_offset = 0.01
    trailing_only_offset_is_reached = True

    # Optimal timeframe
    timeframe = '3m'

    # Hyperopt parameters
    buy_rsi = IntParameter(20, 50, default=40, space='buy', optimize=True)
    sell_rsi = IntParameter(50, 80, default=60, space='sell', optimize=True)

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # MACD
        macd = ta.MACD(dataframe, fastperiod=12, slowperiod=26, signalperiod=9)
        dataframe['macd'] = macd['macd']
        dataframe['macdsignal'] = macd['macdsignal']
        dataframe['macdhist'] = macd['macdhist']

        # RSI
        dataframe['rsi'] = ta.RSI(dataframe, timeperiod=14)

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe['macd'] > dataframe['macdsignal']) &  # MACD bullish
                (dataframe['rsi'] <= self.buy_rsi.value) &  # Oversold RSI
                (dataframe['volume'] > 0)  # Non-zero volume
            ),
            'enter_long'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe['macd'] < dataframe['macdsignal']) |  # MACD bearish
                (dataframe['rsi'] >= self.sell_rsi.value)  # Overbought RSI
            ),
            'exit_long'] = 1
        return dataframe