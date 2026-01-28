from freqtrade.strategy import IStrategy
from freqtrade.strategy import IntParameter
from pandas import DataFrame
import talib.abstract as ta
import freqtrade.vendor.qtpylib.indicators as qtpylib


class SuperStrategy(IStrategy):
    """
    A combined strategy using MACD, RSI, CCI, ADX, and Bollinger Bands
    """

    INTERFACE_VERSION = 3
    timeframe = '3m'
    minimal_roi = {"0": 0.02}
    stoploss = -0.2
    trailing_stop = True
    trailing_stop_positive = 0.01
    trailing_stop_positive_offset = 0.02
    trailing_only_offset_is_reached = True
    startup_candle_count: int = 50

    buy_cci = IntParameter(low=-250, high=-10, default=-50, space='buy', optimize=True)
    sell_cci = IntParameter(low=50, high=250, default=100, space='sell', optimize=True)

    def populate_indicators(self, df: DataFrame, metadata: dict) -> DataFrame:
        macd = ta.MACD(df)
        df['macd'] = macd['macd']
        df['macdsignal'] = macd['macdsignal']
        df['cci'] = ta.CCI(df)
        df['rsi'] = ta.RSI(df, timeperiod=14)
        df['adx'] = ta.ADX(df)

        bb = qtpylib.bollinger_bands(df['close'], window=20, stds=2)
        df['bb_middleband'] = bb['mid']
        df['bb_lowerband'] = bb['lower']
        df['bb_upperband'] = bb['upper']

        return df

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df.loc[
            (
                (df['macd'] > df['macdsignal']) &
                (df['cci'] < self.buy_cci.value) &
                (df['rsi'] > 50) &
                (df['adx'] > 25) &
                (df['close'] < df['bb_middleband']) &
                (df['volume'] > 0)
            ),
            'enter_long'
        ] = 1
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df.loc[
            (
                (df['macd'] < df['macdsignal']) &
                (df['cci'] > self.sell_cci.value) &
                (df['rsi'] > 70) &
                (df['adx'] > 40) &
                (df['volume'] > 0)
            ),
            'exit_long'
        ] = 1
        return df
