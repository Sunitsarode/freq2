from freqtrade.strategy import IStrategy
from pandas import DataFrame
from datetime import datetime
from freqtrade.persistence import Trade
import talib.abstract as ta
import numpy as np

class EnhancedScoreStrategy(IStrategy):
    timeframe = '3m'
    startup_candle_count: int = 50
    use_custom_stoploss = True

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['ema3'] = ta.EMA(dataframe['close'], timeperiod=3)
        dataframe['ema11'] = ta.EMA(dataframe['close'], timeperiod=11)
        dataframe['ema3_prev'] = dataframe['ema3'].shift(1)
        dataframe['ema11_prev'] = dataframe['ema11'].shift(1)

        dataframe['rsi'] = ta.RSI(dataframe['close'], timeperiod=14)

        macd = ta.MACD(dataframe)
        dataframe['macd'] = macd['macd']
        dataframe['macdsignal'] = macd['macdsignal']
        dataframe['macdhist'] = macd['macdhist']


        dataframe['bb_upper'], dataframe['bb_middle'], dataframe['bb_lower'] = ta.BBANDS(dataframe['close'], timeperiod=20)


        dataframe['obv'] = ta.OBV(dataframe)
        dataframe['obv_diff'] = dataframe['obv'].diff()

        stoch = ta.STOCH(dataframe)
        dataframe['stoch_k'] = stoch['slowk']
        dataframe['stoch_d'] = stoch['slowd']
        dataframe['stoch_k_prev'] = dataframe['stoch_k'].shift(1)
        dataframe['stoch_d_prev'] = dataframe['stoch_d'].shift(1)

        return dataframe

    def calculate_score(self, row):
        score = 0

        # RSI Scoring
        if row['rsi'] < 50: score += 5
        if row['rsi'] < 40: score += 10
        if row['rsi'] < 30: score += 10
        if row['rsi'] < 20: score += 10
        if row['rsi'] < 10: score += 10
        if 60 <= row['rsi'] < 70: score -= 5
        if 70 <= row['rsi'] < 90: score -= 10
        if row['rsi'] >= 90: score -= 10

        # EMA Crossover
        if row['ema3'] > row['ema11']: score += 10
        if row['ema3_prev'] < row['ema11_prev'] and row['ema3'] > row['ema11']: score += 20
        if row['ema3_prev'] > row['ema11_prev'] and row['ema3'] < row['ema11']: score -= 20
        if row['ema3'] < row['ema11']: score -= 10

        # MACD
        if row['macd'] > row['macdsignal']: score += 10
        if row['macdhist'] > 0: score += 5
        if row['macd'] < row['macdsignal']: score -= 10
        if row['macdhist'] < 0: score -= 5

       # Bollinger Bands Scoring
        if row['close'] <= row['bb_lower']:
            score += 10
        elif row['close'] < row['bb_lower'] * 1.01:
            score += 5

        if row['close'] >= row['bb_upper']:
            score -= 10
        elif row['close'] > row['bb_upper'] * 0.99:
            score -= 5


        # OBV
        if row['obv_diff'] > 0: score += 5
        elif row['obv_diff'] < 0: score -= 5

        # Stochastic Oscillator
        if row['stoch_k_prev'] < 20 and row['stoch_k'] > row['stoch_d']: score += 10
        if row['stoch_k'] > row['stoch_d']: score += 5
        if row['stoch_k_prev'] > 80 and row['stoch_k'] < row['stoch_d']: score -= 10
        if row['stoch_k'] < row['stoch_d']: score -= 5

        return score

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['score'] = dataframe.apply(self.calculate_score, axis=1)
        dataframe['enter_long'] = 0
        dataframe.loc[dataframe['score'] >= 20, 'enter_long'] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe['score'] = dataframe.apply(self.calculate_score, axis=1)
        dataframe['exit_long'] = 0
        dataframe.loc[dataframe['score'] <= -20, 'exit_long'] = 1
        return dataframe

    def custom_stoploss(self, pair: str, trade: Trade, current_time: datetime,
                        current_rate: float, current_profit: float, **kwargs) -> float:
        dataframe, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if len(dataframe) < 2:
            return 1

        last = dataframe.iloc[-1]
        prev = dataframe.iloc[-2]

        if prev['ema3'] > prev['ema11'] and last['ema3'] < last['ema11']:
            return -0.01

        return 1
