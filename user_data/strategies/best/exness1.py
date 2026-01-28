from freqtrade.strategy import IStrategy
from pandas import DataFrame
import talib.abstract as ta

class ThreeTrendStrategies(IStrategy):
    timeframe = '3m'
    startup_candle_count: int = 200

    def populate_indicators(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['ema20'] = ta.EMA(df['close'], timeperiod=20)
        df['ema50'] = ta.EMA(df['close'], timeperiod=50)
        df['ema200'] = ta.EMA(df['close'], timeperiod=200)

        df['rsi'] = ta.RSI(df['close'], timeperiod=14)
        df['slowk'], df['slowd'] = ta.STOCHRSI(df, timeperiod=14)
        df['adx'] = ta.ADX(df)

        df['bb_upper'], df['bb_middle'], df['bb_lower'] = ta.BBANDS(df['close'], timeperiod=20)

        return df

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['enter_long'] = 0

        # 1. Trend + Pullback Strategy (Trend-following)
        pullback = (
            (df['ema50'] > df['ema200']) &
            (df['close'] > df['ema50']) &
            (df['rsi'] < 40) &
            (df['slowk'] > df['slowd']) &
            (df['slowk'].shift(1) < df['slowd'].shift(1))
        )

        # 2. Breakout Strategy
        breakout = (
            (df['ema20'] > df['ema50']) &
            (df['close'] > df['bb_upper']) &
            (df['adx'] > 25)
        )

        # 3. Reversal Strategy (High Risk)
        reversal = (
            (df['rsi'] > 70) &
            (df['slowk'] < df['slowd']) &
            (df['slowk'].shift(1) > df['slowd'].shift(1))
        )

        df.loc[pullback | breakout | reversal, 'enter_long'] = 1
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['exit_long'] = 0

        exit_pullback = df['rsi'] > 70
        exit_breakout = df['close'] < df['ema20']
        exit_reversal = df['rsi'] < 30

        df.loc[exit_pullback | exit_breakout | exit_reversal, 'exit_long'] = 1
        return df


from freqtrade.strategy import IStrategy
from pandas import DataFrame
import talib.abstract as ta

class TrendPullbackStrategy(IStrategy):
    timeframe = '3m'
    startup_candle_count: int = 200

    stoploss = -0.15
    trailing_stop = True
    trailing_stop_positive = 0.01
    trailing_stop_positive_offset = 0.015
    trailing_only_offset_is_reached = True

    def populate_indicators(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['ema50'] = ta.EMA(df['close'], timeperiod=50)
        df['ema200'] = ta.EMA(df['close'], timeperiod=200)
        df['rsi'] = ta.RSI(df['close'], timeperiod=14)
        df['slowk'], df['slowd'] = ta.STOCHRSI(df, timeperiod=14)
        return df

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['enter_long'] = 0
        df.loc[
            (df['ema50'] > df['ema200']) &
            (df['close'] > df['ema50']) &
            (df['rsi'] < 40) &
            (df['slowk'] > df['slowd']) &
            (df['slowk'].shift(1) < df['slowd'].shift(1)),
            'enter_long'
        ] = 1
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['exit_long'] = 0
        df.loc[df['rsi'] > 70, 'exit_long'] = 1
        return df



from freqtrade.strategy import IStrategy
from pandas import DataFrame
import talib.abstract as ta

class BreakoutStrategy(IStrategy):
    timeframe = '3m'
    startup_candle_count: int = 50

    stoploss = -0.15
    trailing_stop = True
    trailing_stop_positive = 0.012
    trailing_stop_positive_offset = 0.02
    trailing_only_offset_is_reached = True

    def populate_indicators(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['ema20'] = ta.EMA(df['close'], timeperiod=20)
        df['ema50'] = ta.EMA(df['close'], timeperiod=50)
        df['adx'] = ta.ADX(df)
        df['bb_upper'], df['bb_middle'], df['bb_lower'] = ta.BBANDS(df['close'], timeperiod=20)
        return df

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['enter_long'] = 0
        df.loc[
            (df['ema20'] > df['ema50']) &
            (df['close'] > df['bb_upper']) &
            (df['adx'] > 25),
            'enter_long'
        ] = 1
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['exit_long'] = 0
        df.loc[df['close'] < df['ema20'], 'exit_long'] = 1
        return df


from freqtrade.strategy import IStrategy
from pandas import DataFrame
import talib.abstract as ta

class ReversalStrategy(IStrategy):
    timeframe = '3m'
    startup_candle_count: int = 100

    stoploss = -0.12
    trailing_stop = True
    trailing_stop_positive = 0.015
    trailing_stop_positive_offset = 0.025
    trailing_only_offset_is_reached = True

    def populate_indicators(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['rsi'] = ta.RSI(df['close'], timeperiod=14)
        df['slowk'], df['slowd'] = ta.STOCHRSI(df, timeperiod=14)
        return df

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['enter_long'] = 0
        df.loc[
            (df['rsi'] > 70) &
            (df['slowk'] < df['slowd']) &
            (df['slowk'].shift(1) > df['slowd'].shift(1)),
            'enter_long'
        ] = 1
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        df['exit_long'] = 0
        df.loc[df['rsi'] < 30, 'exit_long'] = 1
        return df

