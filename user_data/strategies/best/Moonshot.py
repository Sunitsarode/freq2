from freqtrade.strategy import IStrategy
from pandas import DataFrame
import talib.abstract as ta
import freqtrade.vendor.qtpylib.indicators as qtpylib


class Moonshot(IStrategy):
    INTERFACE_VERSION: int = 3

    minimal_roi = {
        "0": 0.05  # Take 5% profit minimum
    }

    stoploss = -0.30  # Allow bigger room for growth

    timeframe = '5m'

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        if dataframe.empty:
            return dataframe

        # EMA crossover
        dataframe['ema_fast'] = ta.EMA(dataframe, timeperiod=9)
        dataframe['ema_slow'] = ta.EMA(dataframe, timeperiod=21)

        # RSI
        dataframe['rsi'] = ta.RSI(dataframe, timeperiod=14)

        # Bollinger Bands
        bb = qtpylib.bollinger_bands(dataframe['close'], window=20, stds=2)
        dataframe['bb_upperband'] = bb['upper']
        dataframe['bb_lowerband'] = bb['lower']
        dataframe['bb_middleband'] = bb['mid']

        # MACD
        macd = ta.MACD(dataframe)
        dataframe['macd'] = macd['macd']
        dataframe['macdsignal'] = macd['macdsignal']

        # Volume surge
        dataframe['volume_mean_slow'] = dataframe['volume'].rolling(window=30).mean()
        dataframe['volume_surge'] = dataframe['volume'] > 1.5 * dataframe['volume_mean_slow']

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        if dataframe.empty:
            return dataframe

        dataframe.loc[
            (
                (dataframe['ema_fast'] > dataframe['ema_slow']) &  # Bullish EMA crossover
                (dataframe['macd'] > dataframe['macdsignal']) &     # MACD bullish
                (dataframe['rsi'] > 50) &                            # Momentum shift
                (dataframe['close'] > dataframe['bb_middleband']) & # Breakout above average
                (dataframe['volume_surge'])                          # Strong volume
            ),
            'enter_long'
        ] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        if dataframe.empty:
            return dataframe

        dataframe.loc[
            (
                (dataframe['rsi'] > 80) |  # Overbought exit
                (dataframe['close'] < dataframe['ema_slow'])  # Trend breakdown
            ),
            'exit_long'
        ] = 1

        return dataframe
