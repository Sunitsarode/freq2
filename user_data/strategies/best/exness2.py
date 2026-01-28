import pandas as pd
import numpy as np
import talib.abstract as ta
from freqtrade.strategy import IStrategy

class TrendScoreStrategy1(IStrategy):
    """
    Continuous trend scoring strategy: real-time score in [-100,100]
    based on EMA crossovers, TSI, price action, ADX, and volume confirmation.
    """
    timeframe = '5m'
    startup_candle_count = 200

    stoploss = -0.15
    trailing_stop = True
    trailing_stop_positive = 0.02
    trailing_stop_positive_offset = 0.03
    trailing_only_offset_is_reached = True

    def populate_indicators(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        # EMAs
        df['ema9'] = ta.EMA(df['close'], timeperiod=9)
        df['ema21'] = ta.EMA(df['close'], timeperiod=21)
        df['ema50'] = ta.EMA(df['close'], timeperiod=50)
        df['ema100'] = ta.EMA(df['close'], timeperiod=100)
        df['ema200'] = ta.EMA(df['close'], timeperiod=200)

        # EMA crossover scores (scaled and clipped to ±100)
        df['ema9_21_score'] = ((df['ema9'] - df['ema21']) / df['ema21'] * 5000).clip(-100, 100)
        df['ema21_50_score'] = ((df['ema21'] - df['ema50']) / df['ema50'] * 4000).clip(-100, 100)
        df['ema50_200_score'] = ((df['ema50'] - df['ema200']) / df['ema200'] * 3000).clip(-100, 100)
        df['ema100_200_score'] = ((df['ema100'] - df['ema200']) / df['ema200'] * 2000).clip(-100, 100)

        # TSI (True Strength Index) manual implementation
        # TSI = 100 * EMA(EMA(momentum, r1), r2) / EMA(EMA(abs(momentum), r1), r2)
        momentum = df['close'].diff()
        abs_mom = momentum.abs()
        tsi_r1, tsi_r2 = 25, 13
        ema_mom1 = ta.EMA(momentum, timeperiod=tsi_r1)
        ema_mom2 = ta.EMA(ema_mom1, timeperiod=tsi_r2)
        ema_abs1 = ta.EMA(abs_mom, timeperiod=tsi_r1)
        ema_abs2 = ta.EMA(ema_abs1, timeperiod=tsi_r2)
        df['tsi'] = 100 * (ema_mom2 / ema_abs2)
        df['tsi_score'] = df['tsi'].clip(-100, 100)

        # Price Action: HH/HL vs LH/LL over 10 bars
        df['bull_bar'] = ((df['close'] > df['close'].shift(1)) & (df['low'] > df['low'].shift(1))).astype(int)
        df['bear_bar'] = ((df['close'] < df['close'].shift(1)) & (df['high'] < df['high'].shift(1))).astype(int)
        df['bull_count'] = df['bull_bar'].rolling(10).sum()
        df['bear_count'] = df['bear_bar'].rolling(10).sum()
        df['pa_score'] = (((df['bull_count'] - df['bear_count']) / 10) * 100).clip(-100, 100)

        # ADX with DI+/DI-
        df['plus_di'] = ta.PLUS_DI(df)
        df['minus_di'] = ta.MINUS_DI(df)
        df['adx'] = ta.ADX(df)
        df['adx_score'] = ((df['adx'] / 25) * 10 * np.sign(df['plus_di'] - df['minus_di'])).clip(-100, 100)

        # Volume Confirmation
        df['vol_change'] = (df['volume'] / df['volume'].shift(1) - 1).clip(-0.4, 0.4)
        df['vol_score'] = (df['vol_change'] * 25 * np.sign(df['close'] - df['close'].shift(1))).clip(-100, 100)

        return df

    def calculate_trend_score(self, row: pd.Series) -> float:
        # Sum all component scores
        components = [
            row['ema9_21_score'], row['ema21_50_score'], row['ema50_200_score'], row['ema100_200_score'],
            row['tsi_score'], row['pa_score'], row['adx_score'], row['vol_score']
        ]
        raw_sum = sum(components)
        # Normalize from [-800,800] to [-100,100]
        return max(min(raw_sum / 8, 100), -100)

    def populate_entry_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df['trend_score'] = df.apply(self.calculate_trend_score, axis=1)
        df['enter_long'] = 0
        df.loc[df['trend_score'] >= 10, 'enter_long'] = 1
        return df

    def populate_exit_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df['exit_long'] = (df['trend_score'] <= -10).astype(int)
        return df

import pandas as pd
import numpy as np
import talib.abstract as ta
from freqtrade.strategy import IStrategy

class TrendScoreStrategy2(IStrategy):
    timeframe = '5m'
    startup_candle_count: int = 200

    stoploss = -0.15
    trailing_stop = True
    trailing_stop_positive = 0.02
    trailing_stop_positive_offset = 0.03
    trailing_only_offset_is_reached = True

    def get_support_resistance(self, df: pd.DataFrame, window: int = 2, proximity: float = 0.005) -> tuple:
        support_levels = []
        resistance_levels = []

        for i in range(window, len(df) - window):
            low = df['low'].iloc[i]
            high = df['high'].iloc[i]

            # Check for support
            if all(low < df['low'].iloc[i - j] for j in range(1, window + 1)) and \
               all(low < df['low'].iloc[i + j] for j in range(1, window + 1)):
                support_levels.append(low)

            # Check for resistance
            if all(high > df['high'].iloc[i - j] for j in range(1, window + 1)) and \
               all(high > df['high'].iloc[i + j] for j in range(1, window + 1)):
                resistance_levels.append(high)

        # Deduplicate nearby levels within proximity percentage
        def merge_close_levels(levels):
            levels = sorted(set(levels))
            merged = []
            for level in levels:
                if not merged or abs(level - merged[-1]) / merged[-1] > proximity:
                    merged.append(level)
            return merged

        support_levels = merge_close_levels(support_levels)
        resistance_levels = merge_close_levels(resistance_levels)

        return support_levels, resistance_levels

    def populate_indicators(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        # Ensure datetime index for resampling
        df_resample = df.copy()
        df_resample.index = pd.to_datetime(df_resample['date'], unit='s')
        df_1h = df_resample.resample('1h').agg({
            'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'
        }).dropna()
        df_1h = df_resample.resample('1h').agg({...}).dropna()
        last_7d = df_1h[df_1h.index >= (df_1h.index.max() - pd.Timedelta(days=7))]
        self.support_levels, self.resistance_levels = self.get_support_resistance(last_7d)
        print(f"Today's Support Levels (1h): {self.support_levels}")
        print(f"Today's Resistance Levels (1h): {self.resistance_levels}")

        return df

    def populate_entry_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df['enter_long'] = 0
        return df

    def populate_exit_trend(self, df: pd.DataFrame, metadata: dict) -> pd.DataFrame:
        df['exit_long'] = 0
        return df
